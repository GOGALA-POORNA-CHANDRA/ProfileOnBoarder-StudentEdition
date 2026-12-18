import os
import uuid

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models


def resume_upload_path(instance, filename):
    timestamp = uuid.uuid4().hex[:10]
    name, ext = os.path.splitext(filename)
    return f'resumes/{instance.user_id}/{timestamp}_{name}{ext}'


class JobSeekerProfile(models.Model):
    class ProfileStatus(models.TextChoices):
        OPEN_TO_CHANGE = 'open_to_change', 'Open To Change'
        WORKING = 'working', 'Working'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        INACTIVE = 'inactive', 'Inactive'
        ARCHIVED = 'archived', 'Archived'

    class ExtractionStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        SUCCESS = 'success', 'Success'
        FAILED = 'failed', 'Failed'
        MANUAL_REVIEW = 'manual_review', 'Needs Manual Review'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='job_seeker_profile')

    first_name = models.CharField(max_length=150, blank=True, null=True)
    last_name = models.CharField(max_length=150, blank=True, null=True)
    contact_number = models.CharField(max_length=30, blank=True, null=True)
    email_id = models.EmailField(blank=True, null=True)
    total_experience = models.DecimalField(max_digits=4, decimal_places=1, blank=True, null=True, help_text='Total experience in years')
    projects_count = models.PositiveIntegerField(blank=True, null=True)
    current_location = models.CharField(max_length=150, blank=True, null=True)
    qualification = models.CharField(max_length=255, blank=True, null=True)

    profile_status = models.CharField(max_length=20, choices=ProfileStatus.choices, default=ProfileStatus.OPEN_TO_CHANGE)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)

    resume_file = models.FileField(
        upload_to=resume_upload_path,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
        blank=True,
        null=True,
    )
    resume_uploaded_at = models.DateTimeField(blank=True, null=True)

    extraction_status = models.CharField(max_length=20, choices=ExtractionStatus.choices, default=ExtractionStatus.PENDING)
    raw_extracted_data = models.JSONField(blank=True, null=True, help_text='Raw GPT-4 extraction response, kept for audit trail')
    manual_review_required = models.BooleanField(default=False)

    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['profile_status']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f'{self.first_name or ""} {self.last_name or ""}'.strip() or self.user.username

    @property
    def full_name(self):
        return f'{self.first_name or ""} {self.last_name or ""}'.strip() or self.user.username


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class JobSeekerSkill(models.Model):
    class Proficiency(models.TextChoices):
        BEGINNER = 'beginner', 'Beginner'
        INTERMEDIATE = 'intermediate', 'Intermediate'
        ADVANCED = 'advanced', 'Advanced'
        EXPERT = 'expert', 'Expert'

    profile = models.ForeignKey(JobSeekerProfile, on_delete=models.CASCADE, related_name='job_seeker_skills')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='job_seeker_skills')
    proficiency_level = models.CharField(max_length=20, choices=Proficiency.choices, default=Proficiency.INTERMEDIATE)
    years_of_experience = models.DecimalField(max_digits=4, decimal_places=1, blank=True, null=True)

    class Meta:
        unique_together = ('profile', 'skill')

    def __str__(self):
        return f'{self.skill.name} ({self.profile.full_name})'
