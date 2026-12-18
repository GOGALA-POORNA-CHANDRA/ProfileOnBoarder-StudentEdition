from django.urls import path

from . import views

app_name = 'job_seekers'

urlpatterns = [
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('resume/upload/', views.ResumeUploadView.as_view(), name='resume_upload'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/skills/add/', views.AddSkillView.as_view(), name='add_skill'),
    path('profile/skills/<int:skill_id>/remove/', views.RemoveSkillView.as_view(), name='remove_skill'),
    path('matches/', views.MatchesListView.as_view(), name='matches'),
    path('recommendations/', views.RecommendationsListView.as_view(), name='recommendations'),
    path('duplicate-review/', views.DuplicateReviewView.as_view(), name='duplicate_review'),
]
