from django import forms

from .models import JobSeekerProfile, JobSeekerSkill


class ResumeUploadForm(forms.ModelForm):
    class Meta:
        model = JobSeekerProfile
        fields = ['resume_file']
        widgets = {
            'resume_file': forms.ClearableFileInput(attrs={'class': 'form-input', 'accept': 'application/pdf'}),
        }

    def clean_resume_file(self):
        resume = self.cleaned_data['resume_file']
        if not resume.name.lower().endswith('.pdf'):
            raise forms.ValidationError('Only PDF files are accepted.')
        max_bytes = 10 * 1024 * 1024
        if resume.size > max_bytes:
            raise forms.ValidationError('Resume file must be smaller than 10 MB.')
        return resume


class ProfileEditForm(forms.ModelForm):
    class Meta:
        model = JobSeekerProfile
        fields = [
            'first_name', 'last_name', 'contact_number', 'email_id',
            'total_experience', 'projects_count', 'current_location',
            'qualification', 'profile_status',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-input')


class SkillForm(forms.Form):
    skill_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Python, Django, AWS'}))
    proficiency_level = forms.ChoiceField(choices=JobSeekerSkill.Proficiency.choices, widget=forms.Select(attrs={'class': 'form-input'}))
    years_of_experience = forms.DecimalField(max_digits=4, decimal_places=1, required=False, widget=forms.NumberInput(attrs={'class': 'form-input', 'step': '0.5'}))
