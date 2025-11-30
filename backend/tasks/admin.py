from django.contrib import admin
from .models import Task

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'importance', 'estimated_hours', 'last_score', 'updated_at')
    readonly_fields = ('last_score', 'last_components', 'created_at', 'updated_at')
    search_fields = ('id', 'title')
