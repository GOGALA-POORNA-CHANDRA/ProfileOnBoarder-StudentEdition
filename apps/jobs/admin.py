from django.contrib import admin

from .models import JobPosting, ApplicationHistory


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ('job_title', 'employer', 'job_location', 'num_positions', 'posting_status', 'extraction_status', 'created_date')
    list_filter = ('posting_status', 'extraction_status', 'work_from_home')
    search_fields = ('job_title', 'employer__company_name')
    filter_horizontal = ('required_skills',)


@admin.register(ApplicationHistory)
class ApplicationHistoryAdmin(admin.ModelAdmin):
    list_display = ('job_seeker', 'job_posting', 'application_status', 'mock_interview_taken', 'applied_date')
    list_filter = ('application_status', 'mock_interview_taken')
