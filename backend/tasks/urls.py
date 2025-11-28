from django.urls import path
from .views import AnalyzeTasksView, SuggestTasksView

urlpatterns = [
    path('api/tasks/analyze/', AnalyzeTasksView.as_view(), name='tasks-analyze'),
    path('api/tasks/suggest/', SuggestTasksView.as_view(), name='tasks-suggest'),
]
