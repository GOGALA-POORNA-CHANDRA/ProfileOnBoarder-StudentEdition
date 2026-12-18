from django.urls import path

from . import views

app_name = 'users'

urlpatterns = [
    path('', views.LandingPageView.as_view(), name='landing'),
    path('signup/job-seeker/', views.JobSeekerSignUpView.as_view(), name='signup_job_seeker'),
    path('signup/employer/', views.EmployerSignUpView.as_view(), name='signup_employer'),
    path('login/', views.UserLoginView.as_view(), name='login'),
    path('logout/', views.UserLogoutView.as_view(), name='logout'),
    path('dashboard/', views.DashboardRedirectView.as_view(), name='dashboard_redirect'),
]
