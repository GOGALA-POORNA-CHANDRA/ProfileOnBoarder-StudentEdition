from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q


class JobSeekerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_job_seeker


class EmployerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_employer


class SearchMixin:
    """Adds a `?q=` search box to a ListView. Set `search_fields` to a list of
    lookups (e.g. ['job_title__icontains', 'job_location__icontains']) and call
    `self.apply_search(queryset)` at the end of `get_queryset`."""

    search_param = 'q'
    search_fields = []

    def get_search_query(self):
        return self.request.GET.get(self.search_param, '').strip()

    def apply_search(self, queryset):
        query = self.get_search_query()
        if not query or not self.search_fields:
            return queryset
        q_filter = Q()
        for field_lookup in self.search_fields:
            q_filter |= Q(**{field_lookup: query})
        return queryset.filter(q_filter).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.get_search_query()
        return context
