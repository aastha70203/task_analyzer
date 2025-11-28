from django.db import models

class Task(models.Model):
    id = models.CharField(max_length=64, primary_key=True)
    title = models.CharField(max_length=250, blank=True)
    due_date = models.DateField(null=True, blank=True)
    estimated_hours = models.FloatField(default=4.0)
    importance = models.IntegerField(default=5)
    dependencies = models.JSONField(default=list, blank=True)
    last_score = models.FloatField(null=True, blank=True)
    last_components = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.id}: {self.title}"
