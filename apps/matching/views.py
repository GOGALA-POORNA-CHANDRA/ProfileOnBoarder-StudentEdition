from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView

from apps.jobs.models import ApplicationHistory
from apps.job_seekers.models import JobSeekerProfile
from apps.users.mixins import JobSeekerRequiredMixin

from .forms import ChatMessageForm
from .models import MockInterview, SupportChat


class StartMockInterviewView(JobSeekerRequiredMixin, View):
    def post(self, request, application_id, *args, **kwargs):
        profile, _ = JobSeekerProfile.objects.get_or_create(user=request.user)
        application = get_object_or_404(ApplicationHistory, id=application_id, job_seeker=profile)

        from apps.ai_services.tasks import generate_mock_interview_task
        generate_mock_interview_task.delay(application.id)

        messages.success(request, 'Generating your mock interview questions. This can take a minute.')
        return redirect('matching:mock_interview_list', application_id=application.id)


class MockInterviewListView(JobSeekerRequiredMixin, ListView):
    template_name = 'matching/mock_interview_list.html'
    context_object_name = 'attempts'

    def get_queryset(self):
        profile, _ = JobSeekerProfile.objects.get_or_create(user=self.request.user)
        self.application = get_object_or_404(ApplicationHistory, id=self.kwargs['application_id'], job_seeker=profile)
        return MockInterview.objects.filter(application=self.application).order_by('-created_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['application'] = self.application
        return context


class MockInterviewDetailView(JobSeekerRequiredMixin, DetailView):
    model = MockInterview
    template_name = 'matching/mock_interview_detail.html'
    context_object_name = 'interview'

    def get_queryset(self):
        profile, _ = JobSeekerProfile.objects.get_or_create(user=self.request.user)
        return MockInterview.objects.filter(application__job_seeker=profile)

    def post(self, request, *args, **kwargs):
        interview = self.get_object()
        answers = []
        for i, _question in enumerate(interview.interview_questions):
            answers.append(request.POST.get(f'answer_{i}', '').strip())
        interview.user_answers = answers
        interview.save(update_fields=['user_answers'])

        from apps.ai_services.tasks import evaluate_mock_interview_task
        evaluate_mock_interview_task.delay(interview.id)

        messages.success(request, 'Answers submitted. AI feedback is being generated.')
        return redirect('matching:mock_interview_detail', pk=interview.pk)


class SupportChatView(LoginRequiredMixin, TemplateView):
    """Available to both job seekers and employers."""
    template_name = 'matching/chatbot.html'

    def get_or_create_chat(self):
        chat, _ = SupportChat.objects.get_or_create(
            user=self.request.user,
            defaults={'role': self.request.user.role, 'conversation_json': []},
        )
        return chat

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['chat'] = self.get_or_create_chat()
        context['form'] = ChatMessageForm()
        return context

    def post(self, request, *args, **kwargs):
        form = ChatMessageForm(request.POST)
        chat = self.get_or_create_chat()

        if form.is_valid():
            from apps.ai_services.services import SupportChatService

            user_message = form.cleaned_data['message']
            conversation = chat.conversation_json or []
            conversation.append({'role': 'user', 'message': user_message, 'timestamp': timezone.now().isoformat()})

            reply = SupportChatService().get_reply(user=request.user, conversation=conversation)
            conversation.append({'role': 'assistant', 'message': reply, 'timestamp': timezone.now().isoformat()})

            chat.conversation_json = conversation
            chat.role = request.user.role
            chat.save()

        return redirect('matching:chatbot')
