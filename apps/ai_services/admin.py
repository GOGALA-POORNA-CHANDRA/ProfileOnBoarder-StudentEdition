from django.contrib import admin

from .models import PromptTemplate, APICallLog


@admin.register(PromptTemplate)
class PromptTemplateAdmin(admin.ModelAdmin):
    list_display = ('prompt_type', 'version', 'is_active', 'updated_date')
    list_filter = ('is_active',)


@admin.register(APICallLog)
class APICallLogAdmin(admin.ModelAdmin):
    list_display = ('prompt_type', 'model_used', 'input_tokens', 'output_tokens', 'estimated_cost_usd', 'success', 'created_date')
    list_filter = ('prompt_type', 'success', 'model_used')
    readonly_fields = [f.name for f in APICallLog._meta.fields]

    def has_add_permission(self, request):
        return False
