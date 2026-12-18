from django.db import models


class PromptTemplate(models.Model):
    class PromptType(models.TextChoices):
        RESUME_EXTRACTION = 'resume_extraction', 'Resume Extraction'
        JOB_EXTRACTION = 'job_extraction', 'Job Extraction'
        MATCHING = 'matching', 'Job Matching'
        SKILL_GAP = 'skill_gap', 'Skill Gap Analysis'
        MOCK_INTERVIEW = 'mock_interview', 'Mock Interview Generation'
        MOCK_INTERVIEW_FEEDBACK = 'mock_interview_feedback', 'Mock Interview Feedback'
        DUPLICATE_DETECTION = 'duplicate_detection', 'Duplicate Detection'
        SUPPORT_CHAT = 'support_chat', 'Support Chat'

    prompt_type = models.CharField(max_length=40, choices=PromptType.choices, unique=True)
    template_text = models.TextField()
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f'{self.get_prompt_type_display()} (v{self.version})'


class APICallLog(models.Model):
    prompt_type = models.CharField(max_length=40, choices=PromptTemplate.PromptType.choices)
    related_object_id = models.PositiveIntegerField(blank=True, null=True)

    model_used = models.CharField(max_length=50, blank=True)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    estimated_cost_usd = models.DecimalField(max_digits=8, decimal_places=4, default=0)

    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True, null=True)

    created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['prompt_type']),
            models.Index(fields=['created_date']),
        ]
        ordering = ['-created_date']

    def __str__(self):
        return f'{self.prompt_type} @ {self.created_date:%Y-%m-%d %H:%M} ({"ok" if self.success else "FAILED"})'
