from django import forms


class ChatMessageForm(forms.Form):
    message = forms.CharField(
        max_length=1000,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Ask about the platform or the job market...', 'autocomplete': 'off'}),
    )
