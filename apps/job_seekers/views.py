from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView, UpdateView, FormView, ListView

from apps.users.mixins import JobSeekerRequiredMixin, SearchMixin

from .forms import ResumeUploadForm, ProfileEditForm, SkillForm
from .models import JobSeekerProfile, Skill, JobSeekerSkill


class JobSeekerProfileObjectMixin:
    """Ensures every job-seeker view operates on the current user's own profile."""

    def get_profile(self):
        profile, _ = JobSeekerProfile.objects.get_or_create(user=self.request.user)
        return profile


class DashboardView(JobSeekerRequiredMixin, JobSeekerProfileObjectMixin, TemplateView):
    template_name = 'job_seekers/dashboard.html'

    def get_context_data(self, **kwargs):
        from apps.matching.models import JobMatch, RecommendedLearning
        from apps.jobs.models import ApplicationHistory

        context = super().get_context_data(**kwargs)
        profile = self.get_profile()
        context['profile'] = profile
        context['top_matches'] = JobMatch.objects.filter(job_seeker=profile).select_related('job_posting').order_by('-matching_score')[:5]
        context['matches_count'] = JobMatch.objects.filter(job_seeker=profile).count()
        context['applications_count'] = ApplicationHistory.objects.filter(job_seeker=profile).count()
        context['recommendations'] = RecommendedLearning.objects.filter(job_seeker=profile).order_by('-priority_level')[:5]
        return context


class ResumeUploadView(JobSeekerRequiredMixin, JobSeekerProfileObjectMixin, UpdateView):
    model = JobSeekerProfile
    form_class = ResumeUploadForm
    template_name = 'job_seekers/resume_upload.html'
    success_url = reverse_lazy('job_seekers:profile')

    def get_object(self, queryset=None):
        return self.get_profile()

    def form_valid(self, form):
        profile = form.save(commit=False)
        profile.resume_uploaded_at = timezone.now()
        profile.extraction_status = JobSeekerProfile.ExtractionStatus.PENDING
        profile.save()

        from apps.ai_services.tasks import process_resume_upload_task
        process_resume_upload_task.delay(profile.id)

        messages.success(self.request, 'Resume uploaded successfully. Our AI is extracting your details now.')
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['profile'] = self.get_profile()
        return context


class ProfileView(JobSeekerRequiredMixin, JobSeekerProfileObjectMixin, UpdateView):
    model = JobSeekerProfile
    form_class = ProfileEditForm
    template_name = 'job_seekers/profile.html'
    success_url = reverse_lazy('job_seekers:profile')

    def get_object(self, queryset=None):
        return self.get_profile()

    def form_valid(self, form):
        previous_status = JobSeekerProfile.objects.only('profile_status').get(pk=self.object.pk).profile_status
        response = super().form_valid(form)
        messages.success(self.request, 'Profile updated successfully.')

        newly_open_to_change = (
            previous_status != JobSeekerProfile.ProfileStatus.OPEN_TO_CHANGE
            and self.object.profile_status == JobSeekerProfile.ProfileStatus.OPEN_TO_CHANGE
        )
        if newly_open_to_change:
            from apps.ai_services.tasks import run_seeker_matching_task
            run_seeker_matching_task.delay(self.object.id)

        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = self.get_profile()
        context['profile'] = profile
        context['skill_form'] = SkillForm()
        context['job_seeker_skills'] = profile.job_seeker_skills.select_related('skill').all()
        return context


class AddSkillView(JobSeekerRequiredMixin, JobSeekerProfileObjectMixin, FormView):
    form_class = SkillForm
    success_url = reverse_lazy('job_seekers:profile')

    def form_valid(self, form):
        profile = self.get_profile()
        skill_name = form.cleaned_data['skill_name'].strip()
        skill, _ = Skill.objects.get_or_create(name__iexact=skill_name, defaults={'name': skill_name})
        JobSeekerSkill.objects.update_or_create(
            profile=profile,
            skill=skill,
            defaults={
                'proficiency_level': form.cleaned_data['proficiency_level'],
                'years_of_experience': form.cleaned_data['years_of_experience'],
            },
        )
        messages.success(self.request, f'Skill "{skill.name}" added.')

        if profile.profile_status == JobSeekerProfile.ProfileStatus.OPEN_TO_CHANGE:
            from apps.ai_services.tasks import run_seeker_matching_task
            run_seeker_matching_task.delay(profile.id)

        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Could not add skill. Please check the form.')
        return redirect(self.success_url)


class RemoveSkillView(JobSeekerRequiredMixin, JobSeekerProfileObjectMixin, View):
    def post(self, request, skill_id, *args, **kwargs):
        profile = self.get_profile()
        job_seeker_skill = get_object_or_404(JobSeekerSkill, id=skill_id, profile=profile)
        job_seeker_skill.delete()
        messages.success(request, 'Skill removed.')

        if profile.profile_status == JobSeekerProfile.ProfileStatus.OPEN_TO_CHANGE:
            from apps.ai_services.tasks import run_seeker_matching_task
            run_seeker_matching_task.delay(profile.id)

        return redirect('job_seekers:profile')


class MatchesListView(JobSeekerRequiredMixin, SearchMixin, JobSeekerProfileObjectMixin, ListView):
    template_name = 'job_seekers/matches.html'
    context_object_name = 'matches'
    search_fields = [
        'job_posting__job_title__icontains', 'job_posting__job_location__icontains',
        'job_posting__employer__company_name__icontains',
    ]

    def get_queryset(self):
        from apps.matching.models import JobMatch
        queryset = JobMatch.objects.filter(job_seeker=self.get_profile()).select_related('job_posting', 'job_posting__employer').order_by('-matching_score')
        return self.apply_search(queryset)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['profile'] = self.get_profile()
        return context


class RecommendationsListView(JobSeekerRequiredMixin, SearchMixin, JobSeekerProfileObjectMixin, ListView):
    template_name = 'job_seekers/recommendations.html'
    context_object_name = 'recommendations'
    search_fields = ['missing_skill__icontains', 'resource_platform__icontains']

    def get_queryset(self):
        from apps.matching.models import RecommendedLearning
        queryset = RecommendedLearning.objects.filter(job_seeker=self.get_profile()).order_by('-priority_level')
        return self.apply_search(queryset)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['profile'] = self.get_profile()
        return context


class DuplicateReviewView(JobSeekerRequiredMixin, JobSeekerProfileObjectMixin, ListView):
    template_name = 'job_seekers/duplicate_review.html'
    context_object_name = 'flags'

    def get_queryset(self):
        from apps.matching.models import DuplicateProfile
        profile = self.get_profile()
        return DuplicateProfile.objects.filter(
            Q(profile1=profile) | Q(profile2=profile),
            resolution_status=DuplicateProfile.ResolutionStatus.PENDING,
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['profile'] = self.get_profile()
        return context

    def post(self, request, *args, **kwargs):
        from apps.matching.models import DuplicateProfile

        flag_id = request.POST.get('flag_id')
        action = request.POST.get('action')
        flag = get_object_or_404(DuplicateProfile, id=flag_id)
        flag.resolution_status = (
            DuplicateProfile.ResolutionStatus.CONFIRMED if action == 'confirm'
            else DuplicateProfile.ResolutionStatus.DISMISSED
        )
        flag.save()
        messages.success(request, 'Thank you for your response.')
        return redirect('job_seekers:duplicate_review')
