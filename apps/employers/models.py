from django.conf import settings
from django.db import models


class EmployerProfile(models.Model):
    class CompanySize(models.TextChoices):
        MICRO = '1-10', '1-10 employees'
        SMALL = '11-50', '11-50 employees'
        MEDIUM = '51-200', '51-200 employees'
        LARGE = '201-500', '201-500 employees'
        ENTERPRISE = '500+', '500+ employees'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='employer_profile')

    company_name = models.CharField(max_length=255, blank=True, null=True)
    company_size = models.CharField(max_length=20, choices=CompanySize.choices, blank=True, null=True)
    industry = models.CharField(max_length=150, blank=True, null=True)
    headquarters_location = models.CharField(max_length=255, blank=True, null=True)

    is_verified = models.BooleanField(default=False)

    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.company_name or self.user.username
