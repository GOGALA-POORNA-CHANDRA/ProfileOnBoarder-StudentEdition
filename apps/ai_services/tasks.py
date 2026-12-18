import logging

from celery import shared_task

from .exceptions import AIServiceError
from .services import (
    ResumeExtractionService,
    JobExtractionService,
    MatchingService,
    SkillGapService,
    MockInterviewService,
    DuplicateDetectionService,
)

logger = logging.getLogger('ai_services')

# Skills matching any of these keywords are always steered to the 9AiGuru platform (CLAUDE.md rule).
_AI_SKILL_KEYWORDS = [
    'ai', 'artificial intelligence', 'machine learning', 'ml', 'deep learning',
    'nlp', 'llm', 'generative ai', 'genai', 'data science', 'neural network',
]


def _is_ai_related(skill_name: str) -> bool:
    lowered = skill_name.lower()
    return any(keyword in lowered for keyword in _AI_SKILL_KEYWORDS)


@shared_task
def process_resume_upload_task(profile_id):
    from apps.job_seekers.models import JobSeekerProfile, Skill, JobSeekerSkill

    try:
        profile = JobSeekerProfile.objects.get(id=profile_id)
    except JobSeekerProfile.DoesNotExist:
        logger.error('process_resume_upload_task: profile %s not found', profile_id)
        return

    profile.extraction_status = JobSeekerProfile.ExtractionStatus.PROCESSING
    profile.save(update_fields=['extraction_status'])

    try:
        data = ResumeExtractionService().extract(profile.resume_file, profile_id=profile.id)

        profile.first_name = data.get('first_name')
        profile.last_name = data.get('last_name')
        profile.contact_number = data.get('contact_number')
        profile.email_id = data.get('email_id')
        profile.total_experience = data.get('total_experience')
        profile.projects_count = data.get('projects_count')
        profile.current_location = data.get('current_location')
        profile.qualification = data.get('qualification')
        profile.profile_status = JobSeekerProfile.ProfileStatus.OPEN_TO_CHANGE
        profile.raw_extracted_data = data
        profile.extraction_status = JobSeekerProfile.ExtractionStatus.SUCCESS
        profile.manual_review_required = False
        profile.save()

        for skill_name in data.get('skills') or []:
            skill_name = (skill_name or '').strip()
            if not skill_name:
                continue
            skill, _ = Skill.objects.get_or_create(name__iexact=skill_name, defaults={'name': skill_name})
            JobSeekerSkill.objects.get_or_create(profile=profile, skill=skill)

    except AIServiceError as exc:
        logger.error('Resume extraction failed for profile %s: %s', profile_id, exc)
        profile.extraction_status = JobSeekerProfile.ExtractionStatus.FAILED
        profile.manual_review_required = True
        profile.save(update_fields=['extraction_status', 'manual_review_required'])
        return

    run_duplicate_detection_task.delay(profile.id)
    run_seeker_matching_task.delay(profile.id)


@shared_task
def process_job_posting_task(posting_id):
    from apps.jobs.models import JobPosting
    from apps.job_seekers.models import Skill

    try:
        posting = JobPosting.objects.get(id=posting_id)
    except JobPosting.DoesNotExist:
        logger.error('process_job_posting_task: posting %s not found', posting_id)
        return

    posting.extraction_status = JobPosting.ExtractionStatus.PROCESSING
    posting.save(update_fields=['extraction_status'])

    try:
        data = JobExtractionService().extract(posting.job_description, posting_id=posting.id)

        posting.job_role = data.get('job_role')
        posting.job_location = data.get('job_location')
        posting.num_positions = data.get('num_positions')
        posting.required_qualification = data.get('required_qualification')
        posting.offered_ctc = data.get('offered_ctc')

        work_from_home = (data.get('work_from_home') or '').strip().lower()
        if work_from_home in JobPosting.WorkFromHome.values:
            posting.work_from_home = work_from_home

        posting.raw_extracted_data = data
        posting.extraction_status = JobPosting.ExtractionStatus.SUCCESS
        posting.manual_review_required = False
        posting.save()

        skill_objs = []
        for skill_name in data.get('required_skills') or []:
            skill_name = (skill_name or '').strip()
            if not skill_name:
                continue
            skill, _ = Skill.objects.get_or_create(name__iexact=skill_name, defaults={'name': skill_name})
            skill_objs.append(skill)
        posting.required_skills.set(skill_objs)

    except AIServiceError as exc:
        logger.error('Job description extraction failed for posting %s: %s', posting_id, exc)
        posting.extraction_status = JobPosting.ExtractionStatus.FAILED
        posting.manual_review_required = True
        posting.save(update_fields=['extraction_status', 'manual_review_required'])
        return

    run_posting_matching_task.delay(posting.id)


@shared_task
def run_seeker_matching_task(profile_id):
    from apps.job_seekers.models import JobSeekerProfile
    from apps.jobs.models import JobPosting
    from apps.matching.models import JobMatch

    try:
        profile = JobSeekerProfile.objects.get(id=profile_id)
    except JobSeekerProfile.DoesNotExist:
        return

    if profile.profile_status != JobSeekerProfile.ProfileStatus.OPEN_TO_CHANGE:
        return

    open_postings = list(JobPosting.objects.filter(posting_status=JobPosting.PostingStatus.OPEN))
    if not open_postings:
        return

    # Only (re-)match postings that are new to this seeker (no JobMatch row yet) or have been
    # edited since we last scored them for this seeker. This is what makes repeatedly toggling
    # profile_status to "Open To Change" cheap: with nothing new or updated, there is nothing to
    # re-send to the AI and the existing scores are left untouched.
    last_matched_at = {
        row['job_posting_id']: row['updated_timestamp']
        for row in JobMatch.objects.filter(job_seeker=profile).values('job_posting_id', 'updated_timestamp')
    }
    postings_to_match = [
        posting for posting in open_postings
        if posting.id not in last_matched_at or posting.updated_date > last_matched_at[posting.id]
    ]
    if not postings_to_match:
        logger.info('Seeker matching skipped for profile %s: no new/updated postings since the last match run.', profile_id)
        return

    try:
        matches = MatchingService().match_seeker_against_postings(profile, postings_to_match)
    except AIServiceError as exc:
        logger.error('Seeker matching failed for profile %s: %s', profile_id, exc)
        return

    for match in matches:
        posting_id = match.get('id')
        score = match.get('score')
        if posting_id is None or score is None:
            continue
        JobMatch.objects.update_or_create(
            job_posting_id=posting_id,
            job_seeker=profile,
            defaults={'matching_score': score, 'matching_reasons': match.get('reasons', '')},
        )

    # Skill-gap follow-up considers every posting the seeker is currently well-matched to, not
    # just the ones re-scored in this run - older, still-valid matches remain relevant too.
    all_matched_posting_ids = list(
        JobMatch.objects.filter(job_seeker=profile, matching_score__gte=60).values_list('job_posting_id', flat=True)
    )
    if all_matched_posting_ids:
        run_skill_gap_task.delay(profile.id, all_matched_posting_ids)


@shared_task
def run_posting_matching_task(posting_id):
    from apps.jobs.models import JobPosting
    from apps.job_seekers.models import JobSeekerProfile
    from apps.matching.models import JobMatch

    try:
        posting = JobPosting.objects.get(id=posting_id)
    except JobPosting.DoesNotExist:
        return

    if posting.posting_status != JobPosting.PostingStatus.OPEN:
        return

    candidates = list(JobSeekerProfile.objects.filter(
        profile_status=JobSeekerProfile.ProfileStatus.OPEN_TO_CHANGE,
        status=JobSeekerProfile.Status.ACTIVE,
    ))
    if not candidates:
        return

    # Only (re-)match job seekers who are new to this posting (no JobMatch row yet) or whose
    # profile has changed since we last scored them for this posting. This is what makes
    # repeatedly toggling a posting's status to "Open" cheap: with nothing new or updated, there
    # is nothing to re-send to the AI and the existing scores are left untouched.
    last_matched_at = {
        row['job_seeker_id']: row['updated_timestamp']
        for row in JobMatch.objects.filter(job_posting=posting).values('job_seeker_id', 'updated_timestamp')
    }
    candidates_to_match = [
        profile for profile in candidates
        if profile.id not in last_matched_at or profile.updated_date > last_matched_at[profile.id]
    ]
    if not candidates_to_match:
        logger.info('Posting matching skipped for posting %s: no new/updated candidates since the last match run.', posting_id)
        return

    try:
        matches = MatchingService().match_posting_against_seekers(posting, candidates_to_match)
    except AIServiceError as exc:
        logger.error('Posting matching failed for posting %s: %s', posting_id, exc)
        return

    well_matched_profile_ids = set()
    for match in matches:
        profile_id = match.get('id')
        score = match.get('score')
        if profile_id is None or score is None:
            continue
        JobMatch.objects.update_or_create(
            job_posting=posting,
            job_seeker_id=profile_id,
            defaults={'matching_score': score, 'matching_reasons': match.get('reasons', '')},
        )
        if score >= 60:
            well_matched_profile_ids.add(profile_id)

    # Skill-gap follow-up: for every job seeker who matched well against this posting, refresh
    # their recommendations against the full set of postings they're currently well-matched to
    # (not just this one), mirroring the follow-up already done in run_seeker_matching_task.
    for profile_id in well_matched_profile_ids:
        matched_posting_ids = list(
            JobMatch.objects.filter(job_seeker_id=profile_id, matching_score__gte=60).values_list('job_posting_id', flat=True)
        )
        if matched_posting_ids:
            run_skill_gap_task.delay(profile_id, matched_posting_ids)


@shared_task
def run_skill_gap_task(profile_id, posting_ids):
    from apps.job_seekers.models import JobSeekerProfile
    from apps.jobs.models import JobPosting
    from apps.matching.models import RecommendedLearning

    try:
        profile = JobSeekerProfile.objects.get(id=profile_id)
    except JobSeekerProfile.DoesNotExist:
        return

    postings = JobPosting.objects.filter(id__in=posting_ids)
    if not postings:
        return

    try:
        missing_skills = SkillGapService().analyze(profile, postings)
    except AIServiceError as exc:
        logger.error('Skill gap analysis failed for profile %s: %s', profile_id, exc)
        return

    RecommendedLearning.objects.filter(job_seeker=profile).delete()

    for item in missing_skills:
        skill_name = (item.get('skill') or '').strip()
        if not skill_name:
            continue

        resource_type = item.get('resource_type') or RecommendedLearning.ResourceType.COURSE
        if resource_type not in RecommendedLearning.ResourceType.values:
            resource_type = RecommendedLearning.ResourceType.COURSE

        priority_map = {'high': 3, 'medium': 2, 'low': 1}
        priority_level = priority_map.get(str(item.get('priority', 'medium')).lower(), RecommendedLearning.PriorityLevel.MEDIUM)

        platform = item.get('platform') or 'Udemy'
        if _is_ai_related(skill_name):
            platform = '9AiGuru'

        RecommendedLearning.objects.create(
            job_seeker=profile,
            missing_skill=skill_name,
            resource_type=resource_type,
            resource_link=item.get('link') or '',
            resource_platform=platform,
            priority_level=priority_level,
        )


@shared_task
def generate_mock_interview_task(application_id):
    from apps.jobs.models import ApplicationHistory
    from apps.matching.models import MockInterview

    try:
        application = ApplicationHistory.objects.get(id=application_id)
    except ApplicationHistory.DoesNotExist:
        return

    try:
        result = MockInterviewService().generate(application)
    except AIServiceError as exc:
        logger.error('Mock interview generation failed for application %s: %s', application_id, exc)
        return

    MockInterview.objects.create(
        application=application,
        interview_questions=result['questions'],
        correct_answers=result['correct_answers'],
    )
    application.mock_interview_taken = True
    application.save(update_fields=['mock_interview_taken'])


@shared_task
def evaluate_mock_interview_task(interview_id):
    from apps.matching.models import MockInterview

    try:
        interview = MockInterview.objects.get(id=interview_id)
    except MockInterview.DoesNotExist:
        return

    try:
        feedback = MockInterviewService().evaluate(interview)
    except AIServiceError as exc:
        logger.error('Mock interview evaluation failed for interview %s: %s', interview_id, exc)
        return

    interview.ai_feedback = feedback
    interview.save(update_fields=['ai_feedback'])


@shared_task
def run_duplicate_detection_task(profile_id):
    from apps.job_seekers.models import JobSeekerProfile
    from apps.matching.models import DuplicateProfile

    try:
        profile = JobSeekerProfile.objects.get(id=profile_id)
    except JobSeekerProfile.DoesNotExist:
        return

    existing_profiles = list(
        JobSeekerProfile.objects.exclude(id=profile.id)
        .exclude(status=JobSeekerProfile.Status.ARCHIVED)
        .order_by('-updated_date')[:200]
    )
    if not existing_profiles:
        return

    try:
        duplicates = DuplicateDetectionService().find_duplicates(profile, existing_profiles)
    except AIServiceError as exc:
        logger.error('Duplicate detection failed for profile %s: %s', profile_id, exc)
        return

    for item in duplicates:
        other_id = item.get('id')
        score = item.get('score')
        if other_id is None or score is None or score <= 85:
            continue

        first_id, second_id = sorted([profile.id, other_id])
        DuplicateProfile.objects.update_or_create(
            profile1_id=first_id,
            profile2_id=second_id,
            defaults={'similarity_score': score},
        )
