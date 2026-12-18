from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import TemplateView, UpdateView

from apps.users.mixins import EmployerRequiredMixin

from .models import EmployerProfile
from .forms import EmployerProfileForm


class EmployerProfileObjectMixin:
    """Ensures every employer view operates on the current user's own company profile."""

    def get_profile(self):
        profile, _ = EmployerProfile.objects.get_or_create(user=self.request.user)
        return profile


class DashboardView(EmployerRequiredMixin, EmployerProfileObjectMixin, TemplateView):
    template_name = 'employers/dashboard.html'

    def get_context_data(self, **kwargs):
        from apps.jobs.models import JobPosting, ApplicationHistory

        context = super().get_context_data(**kwargs)
        profile = self.get_profile()
        postings = JobPosting.objects.filter(employer=profile).order_by('-created_date')

        context['profile'] = profile
        context['postings'] = postings[:5]
        context['postings_count'] = postings.count()
        context['open_postings_count'] = postings.filter(posting_status=JobPosting.PostingStatus.OPEN).count()
        context['applications_count'] = ApplicationHistory.objects.filter(job_posting__employer=profile).count()
        return context


class ProfileView(EmployerRequiredMixin, EmployerProfileObjectMixin, UpdateView):
    model = EmployerProfile
    form_class = EmployerProfileForm
    template_name = 'employers/profile.html'
    success_url = reverse_lazy('employers:profile')

    def get_object(self, queryset=None):
        return self.get_profile()

    def form_valid(self, form):
        messages.success(self.request, 'Company profile updated successfully.')
        return super().form_valid(form)
