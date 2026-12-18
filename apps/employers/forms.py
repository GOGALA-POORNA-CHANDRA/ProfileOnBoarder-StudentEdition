from django import forms

from .models import EmployerProfile


class EmployerProfileForm(forms.ModelForm):
    company_name = forms.CharField(max_length=255, required=True)

    class Meta:
        model = EmployerProfile
        fields = ['company_name', 'company_size', 'industry', 'headquarters_location']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-input')
