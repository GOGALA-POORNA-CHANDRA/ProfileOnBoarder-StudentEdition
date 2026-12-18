from django.conf import settings
from django.db import models


class JobMatch(models.Model):
    job_posting = models.ForeignKey('jobs.JobPosting', on_delete=models.CASCADE, related_name='matches')
    job_seeker = models.ForeignKey('job_seekers.JobSeekerProfile', on_delete=models.CASCADE, related_name='matches')

    matching_score = models.PositiveSmallIntegerField(help_text='AI matching score, 0-100')
    matching_reasons = models.TextField(blank=True, null=True)

    created_timestamp = models.DateTimeField(auto_now_add=True)
    updated_timestamp = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('job_posting', 'job_seeker')
        indexes = [models.Index(fields=['matching_score'])]
        ordering = ['-matching_score']

    def __str__(self):
        return f'{self.job_seeker.full_name} <-> {self.job_posting.job_title}: {self.matching_score}%'


class RecommendedLearning(models.Model):
    class ResourceType(models.TextChoices):
        COURSE = 'course', 'Course'
        CERTIFICATION = 'certification', 'Certification'
        TUTORIAL = 'tutorial', 'Tutorial'
        ARTICLE = 'article', 'Article'

    class PriorityLevel(models.IntegerChoices):
        LOW = 1, 'Low'
        MEDIUM = 2, 'Medium'
        HIGH = 3, 'High'

    job_seeker = models.ForeignKey('job_seekers.JobSeekerProfile', on_delete=models.CASCADE, related_name='recommended_learning')

    missing_skill = models.CharField(max_length=150)
    resource_type = models.CharField(max_length=20, choices=ResourceType.choices, default=ResourceType.COURSE)
    resource_link = models.URLField(blank=True, null=True)
    resource_platform = models.CharField(max_length=100, blank=True, null=True)
    priority_level = models.PositiveSmallIntegerField(choices=PriorityLevel.choices, default=PriorityLevel.MEDIUM)

    created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-priority_level', 'missing_skill']

    def __str__(self):
        return f'{self.missing_skill} ({self.get_priority_level_display()})'


class DuplicateProfile(models.Model):
    class ResolutionStatus(models.TextChoices):
        PENDING = 'pending', 'Pending Review'
        CONFIRMED = 'confirmed', 'Confirmed Duplicate'
        DISMISSED = 'dismissed', 'Not a Duplicate'

    profile1 = models.ForeignKey('job_seekers.JobSeekerProfile', on_delete=models.CASCADE, related_name='duplicate_flags_as_profile1')
    profile2 = models.ForeignKey('job_seekers.JobSeekerProfile', on_delete=models.CASCADE, related_name='duplicate_flags_as_profile2')

    similarity_score = models.PositiveSmallIntegerField(help_text='AI similarity score, 0-100')
    flagged_date = models.DateTimeField(auto_now_add=True)
    resolution_status = models.CharField(max_length=20, choices=ResolutionStatus.choices, default=ResolutionStatus.PENDING)

    class Meta:
        unique_together = ('profile1', 'profile2')

    def __str__(self):
        return f'{self.profile1} vs {self.profile2}: {self.similarity_score}%'


class MockInterview(models.Model):
    application = models.ForeignKey('jobs.ApplicationHistory', on_delete=models.CASCADE, related_name='mock_interviews')

    interview_questions = models.JSONField(default=list, help_text='List of generated interview questions')
    correct_answers = models.JSONField(default=list, help_text='Model/sample answers per question')
    user_answers = models.JSONField(default=list, blank=True, help_text='Answers submitted by the job seeker')
    ai_feedback = models.JSONField(blank=True, null=True, help_text='Per-question and overall AI feedback')

    created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_date']

    def __str__(self):
        return f'Mock interview for {self.application} @ {self.created_date:%Y-%m-%d %H:%M}'


class SupportChat(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='support_chats')
    role = models.CharField(max_length=20)
    conversation_json = models.JSONField(default=list, help_text='List of {role, message, timestamp} turns')

    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Support chat with {self.user.username}'
