from django import forms

from .models import JobPosting


class JobPostingForm(forms.ModelForm):
    class Meta:
        model = JobPosting
        fields = ['job_title', 'job_description']
        widgets = {
            'job_title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Senior Backend Engineer'}),
            'job_description': forms.Textarea(attrs={'class': 'form-input', 'rows': 12, 'placeholder': 'Paste the full job description here (responsibilities, requirements, location, CTC, etc.)'}),
        }

    def clean_job_description(self):
        description = self.cleaned_data['job_description'].strip()
        if len(description) < 200:
            raise forms.ValidationError('Job description must be at least 200 characters so our AI can extract accurate details.')
        if len(description) > 6000:
            raise forms.ValidationError('Job description must not exceed 6000 characters.')
        return description
