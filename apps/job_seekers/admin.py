from django.contrib import admin

from .models import JobSeekerProfile, Skill, JobSeekerSkill


class JobSeekerSkillInline(admin.TabularInline):
    model = JobSeekerSkill
    extra = 0


@admin.register(JobSeekerProfile)
class JobSeekerProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user', 'profile_status', 'status', 'extraction_status', 'total_experience', 'current_location', 'updated_date')
    list_filter = ('profile_status', 'status', 'extraction_status')
    search_fields = ('first_name', 'last_name', 'email_id', 'user__username')
    inlines = [JobSeekerSkillInline]


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    search_fields = ('name',)
