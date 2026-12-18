from django.urls import path

from . import views

app_name = 'jobs'

urlpatterns = [
    path('post/', views.JobPostingCreateView.as_view(), name='create_posting'),
    path('my-postings/', views.MyPostingsListView.as_view(), name='my_postings'),
    path('postings/<int:pk>/', views.PostingDetailView.as_view(), name='posting_detail'),
    path('postings/<int:pk>/edit/', views.JobPostingUpdateView.as_view(), name='edit_posting'),
    path('postings/<int:pk>/status/', views.PostingStatusUpdateView.as_view(), name='update_status'),

    path('browse/', views.BrowseJobsListView.as_view(), name='browse'),
    path('apply/<int:pk>/', views.ApplyToJobView.as_view(), name='apply'),
    path('my-applications/', views.MyApplicationsListView.as_view(), name='my_applications'),
]
