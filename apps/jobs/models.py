from django.conf import settings
from django.db import models


class JobPosting(models.Model):
    class PostingStatus(models.TextChoices):
        OPEN = 'open', 'Open'
        CLOSED = 'closed', 'Closed'
        FILLED = 'filled', 'Filled'

    class WorkFromHome(models.TextChoices):
        YES = 'yes', 'Yes'
        NO = 'no', 'No'
        HYBRID = 'hybrid', 'Hybrid'

    class ExtractionStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        SUCCESS = 'success', 'Success'
        FAILED = 'failed', 'Failed'
        MANUAL_REVIEW = 'manual_review', 'Needs Manual Review'

    employer = models.ForeignKey('employers.EmployerProfile', on_delete=models.CASCADE, related_name='job_postings')

    job_title = models.CharField(max_length=255)
    job_description = models.TextField(help_text='Raw job description text supplied by the employer')

    # AI-extracted fields (kept separate from the raw description, per CLAUDE.md)
    job_role = models.CharField(max_length=255, blank=True, null=True)
    job_location = models.CharField(max_length=255, blank=True, null=True)
    num_positions = models.PositiveIntegerField(blank=True, null=True)
    required_qualification = models.CharField(max_length=255, blank=True, null=True)
    required_skills = models.ManyToManyField('job_seekers.Skill', blank=True, related_name='job_postings')
    offered_ctc = models.CharField(max_length=100, blank=True, null=True)
    work_from_home = models.CharField(max_length=10, choices=WorkFromHome.choices, blank=True, null=True)

    posting_status = models.CharField(max_length=20, choices=PostingStatus.choices, default=PostingStatus.OPEN)

    extraction_status = models.CharField(max_length=20, choices=ExtractionStatus.choices, default=ExtractionStatus.PENDING)
    raw_extracted_data = models.JSONField(blank=True, null=True, help_text='Raw GPT-4 extraction response, kept for audit trail')
    manual_review_required = models.BooleanField(default=False)

    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['posting_status']),
        ]
        ordering = ['-created_date']

    def __str__(self):
        return f'{self.job_title} @ {self.employer.company_name}'


class ApplicationHistory(models.Model):
    class ApplicationStatus(models.TextChoices):
        APPLIED = 'applied', 'Applied'
        INTERVIEW_SCHEDULED = 'interview_scheduled', 'Interview Scheduled'
        REJECTED = 'rejected', 'Rejected'
        OFFERED = 'offered', 'Offered'

    job_posting = models.ForeignKey(JobPosting, on_delete=models.CASCADE, related_name='applications')
    job_seeker = models.ForeignKey('job_seekers.JobSeekerProfile', on_delete=models.CASCADE, related_name='applications')

    application_status = models.CharField(max_length=25, choices=ApplicationStatus.choices, default=ApplicationStatus.APPLIED)
    applied_date = models.DateTimeField(auto_now_add=True)
    mock_interview_taken = models.BooleanField(default=False)

    class Meta:
        unique_together = ('job_posting', 'job_seeker')
        ordering = ['-applied_date']

    def __str__(self):
        return f'{self.job_seeker.full_name} -> {self.job_posting.job_title}'
