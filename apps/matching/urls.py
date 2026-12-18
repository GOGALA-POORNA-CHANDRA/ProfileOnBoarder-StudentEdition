from django.urls import path

from . import views

app_name = 'matching'

urlpatterns = [
    path('mock-interview/start/<int:application_id>/', views.StartMockInterviewView.as_view(), name='start_mock_interview'),
    path('mock-interview/application/<int:application_id>/', views.MockInterviewListView.as_view(), name='mock_interview_list'),
    path('mock-interview/<int:pk>/', views.MockInterviewDetailView.as_view(), name='mock_interview_detail'),
    path('chatbot/', views.SupportChatView.as_view(), name='chatbot'),
]
