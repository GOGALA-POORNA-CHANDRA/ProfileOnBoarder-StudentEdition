from django.contrib import admin

from .models import EmployerProfile


@admin.register(EmployerProfile)
class EmployerProfileAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'user', 'industry', 'company_size', 'is_verified', 'updated_date')
    list_filter = ('is_verified', 'company_size')
    search_fields = ('company_name', 'user__username')
