from django.contrib import admin

from .models import JobMatch, RecommendedLearning, DuplicateProfile, MockInterview, SupportChat


@admin.register(JobMatch)
class JobMatchAdmin(admin.ModelAdmin):
    list_display = ('job_seeker', 'job_posting', 'matching_score', 'created_timestamp')
    list_filter = ('matching_score',)


@admin.register(RecommendedLearning)
class RecommendedLearningAdmin(admin.ModelAdmin):
    list_display = ('job_seeker', 'missing_skill', 'resource_type', 'priority_level', 'created_date')
    list_filter = ('resource_type', 'priority_level')


@admin.register(DuplicateProfile)
class DuplicateProfileAdmin(admin.ModelAdmin):
    list_display = ('profile1', 'profile2', 'similarity_score', 'resolution_status', 'flagged_date')
    list_filter = ('resolution_status',)


@admin.register(MockInterview)
class MockInterviewAdmin(admin.ModelAdmin):
    list_display = ('application', 'created_date')


@admin.register(SupportChat)
class SupportChatAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'updated_date')
