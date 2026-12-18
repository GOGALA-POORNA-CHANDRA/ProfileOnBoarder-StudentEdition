from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, RedirectView

from .forms import JobSeekerSignUpForm, EmployerSignUpForm, LoginForm
from .models import User


class LandingPageView(TemplateView):
    template_name = 'users/landing.html'

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('users:dashboard_redirect')
        return super().get(request, *args, **kwargs)


class JobSeekerSignUpView(CreateView):
    model = User
    form_class = JobSeekerSignUpForm
    template_name = 'users/signup.html'
    success_url = reverse_lazy('users:dashboard_redirect')
    extra_context = {'role_label': 'Job Seeker', 'signup_type': 'job_seeker'}

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response


class EmployerSignUpView(CreateView):
    model = User
    form_class = EmployerSignUpForm
    template_name = 'users/signup.html'
    success_url = reverse_lazy('users:dashboard_redirect')
    extra_context = {'role_label': 'Employer', 'signup_type': 'employer'}

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response


class UserLoginView(LoginView):
    template_name = 'users/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True


class UserLogoutView(LogoutView):
    next_page = reverse_lazy('users:login')


class DashboardRedirectView(LoginRequiredMixin, RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        if self.request.user.is_job_seeker:
            return reverse_lazy('job_seekers:dashboard')
        if self.request.user.is_employer:
            return reverse_lazy('employers:dashboard')
        if self.request.user.is_staff:
            return reverse_lazy('admin:index')
        return reverse_lazy('users:login')
