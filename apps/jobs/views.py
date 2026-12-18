from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from apps.employers.models import EmployerProfile
from apps.job_seekers.models import JobSeekerProfile
from apps.users.mixins import EmployerRequiredMixin, JobSeekerRequiredMixin, SearchMixin

from .forms import JobPostingForm
from .models import JobPosting, ApplicationHistory


class JobPostingCreateView(EmployerRequiredMixin, CreateView):
    model = JobPosting
    form_class = JobPostingForm
    template_name = 'jobs/posting_create.html'
    success_url = reverse_lazy('jobs:my_postings')

    def form_valid(self, form):
        employer_profile, _ = EmployerProfile.objects.get_or_create(user=self.request.user)
        posting = form.save(commit=False)
        posting.employer = employer_profile
        posting.save()

        from apps.ai_services.tasks import process_job_posting_task
        process_job_posting_task.delay(posting.id)

        messages.success(self.request, 'Job posting submitted. Our AI is extracting the key details now.')
        self.object = posting
        return redirect(self.success_url)


class JobPostingUpdateView(EmployerRequiredMixin, UpdateView):
    model = JobPosting
    form_class = JobPostingForm
    template_name = 'jobs/posting_edit.html'

    def get_queryset(self):
        employer_profile, _ = EmployerProfile.objects.get_or_create(user=self.request.user)
        return JobPosting.objects.filter(employer=employer_profile)

    def form_valid(self, form):
        posting = form.save(commit=False)
        posting.extraction_status = JobPosting.ExtractionStatus.PENDING
        posting.save()

        # Details changed, so the previously-extracted fields (role, skills, etc.) are stale -
        # re-run extraction, which itself re-triggers posting matching once it succeeds.
        from apps.ai_services.tasks import process_job_posting_task
        process_job_posting_task.delay(posting.id)

        messages.success(self.request, 'Job posting updated. Our AI is re-extracting the key details now.')
        return redirect('jobs:posting_detail', pk=posting.pk)


class MyPostingsListView(EmployerRequiredMixin, SearchMixin, ListView):
    template_name = 'jobs/my_postings.html'
    context_object_name = 'postings'
    paginate_by = 10
    search_fields = ['job_title__icontains', 'job_role__icontains', 'job_location__icontains', 'offered_ctc__icontains']

    def get_queryset(self):
        employer_profile, _ = EmployerProfile.objects.get_or_create(user=self.request.user)
        queryset = JobPosting.objects.filter(employer=employer_profile).order_by('-created_date')
        return self.apply_search(queryset)


class PostingDetailView(EmployerRequiredMixin, DetailView):
    model = JobPosting
    template_name = 'jobs/posting_detail.html'
    context_object_name = 'posting'

    def get_queryset(self):
        employer_profile, _ = EmployerProfile.objects.get_or_create(user=self.request.user)
        return JobPosting.objects.filter(employer=employer_profile)

    def get_context_data(self, **kwargs):
        from apps.matching.models import JobMatch

        context = super().get_context_data(**kwargs)

        candidate_query = self.request.GET.get('candidate_q', '').strip()
        matches = JobMatch.objects.filter(job_posting=self.object).select_related('job_seeker').order_by('-matching_score')
        if candidate_query:
            matches = matches.filter(
                Q(job_seeker__first_name__icontains=candidate_query)
                | Q(job_seeker__last_name__icontains=candidate_query)
                | Q(job_seeker__current_location__icontains=candidate_query)
                | Q(job_seeker__qualification__icontains=candidate_query)
            )
        context['matches'] = matches[:20]
        context['candidate_query'] = candidate_query

        applicant_query = self.request.GET.get('applicant_q', '').strip()
        applicants = ApplicationHistory.objects.filter(job_posting=self.object).select_related('job_seeker')
        if applicant_query:
            applicants = applicants.filter(
                Q(job_seeker__first_name__icontains=applicant_query)
                | Q(job_seeker__last_name__icontains=applicant_query)
                | Q(application_status__icontains=applicant_query)
            )
        context['applicants'] = applicants
        context['applicant_query'] = applicant_query

        return context


class PostingStatusUpdateView(EmployerRequiredMixin, View):
    def post(self, request, pk, *args, **kwargs):
        employer_profile, _ = EmployerProfile.objects.get_or_create(user=request.user)
        posting = get_object_or_404(JobPosting, pk=pk, employer=employer_profile)
        new_status = request.POST.get('posting_status')
        if new_status in JobPosting.PostingStatus.values:
            previous_status = posting.posting_status
            posting.posting_status = new_status
            posting.save(update_fields=['posting_status', 'updated_date'])
            messages.success(request, f'Posting status updated to "{posting.get_posting_status_display()}".')

            reopened = new_status == JobPosting.PostingStatus.OPEN and previous_status != JobPosting.PostingStatus.OPEN
            if reopened:
                from apps.ai_services.tasks import run_posting_matching_task
                run_posting_matching_task.delay(posting.id)

        return redirect('jobs:posting_detail', pk=posting.pk)


class BrowseJobsListView(JobSeekerRequiredMixin, SearchMixin, ListView):
    model = JobPosting
    template_name = 'jobs/browse.html'
    context_object_name = 'postings'
    paginate_by = 12
    search_fields = [
        'job_title__icontains', 'job_role__icontains', 'job_location__icontains',
        'employer__company_name__icontains', 'required_skills__name__icontains',
    ]

    def get_queryset(self):
        queryset = JobPosting.objects.filter(posting_status=JobPosting.PostingStatus.OPEN).select_related('employer').order_by('-created_date')
        return self.apply_search(queryset)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile, _ = JobSeekerProfile.objects.get_or_create(user=self.request.user)
        context['applied_posting_ids'] = set(
            ApplicationHistory.objects.filter(job_seeker=profile).values_list('job_posting_id', flat=True)
        )
        return context


class ApplyToJobView(JobSeekerRequiredMixin, View):
    def post(self, request, pk, *args, **kwargs):
        profile, _ = JobSeekerProfile.objects.get_or_create(user=request.user)
        posting = get_object_or_404(JobPosting, pk=pk, posting_status=JobPosting.PostingStatus.OPEN)
        _, created = ApplicationHistory.objects.get_or_create(job_posting=posting, job_seeker=profile)
        if created:
            messages.success(request, f'You applied to "{posting.job_title}". Mock interview prep is now available.')
        else:
            messages.info(request, 'You already applied to this job posting.')
        return redirect('jobs:my_applications')


class MyApplicationsListView(JobSeekerRequiredMixin, SearchMixin, ListView):
    template_name = 'jobs/my_applications.html'
    context_object_name = 'applications'
    search_fields = [
        'job_posting__job_title__icontains', 'job_posting__employer__company_name__icontains',
        'application_status__icontains',
    ]

    def get_queryset(self):
        profile, _ = JobSeekerProfile.objects.get_or_create(user=self.request.user)
        queryset = ApplicationHistory.objects.filter(job_seeker=profile).select_related('job_posting', 'job_posting__employer').order_by('-applied_date')
        return self.apply_search(queryset)
