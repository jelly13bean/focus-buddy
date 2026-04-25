from django.db import models


class DistractionApp(models.Model):
    name = models.CharField(max_length=120, unique=True)
    category = models.CharField(max_length=80, default="general")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]


class ActivityLog(models.Model):
    timestamp = models.DateTimeField(auto_now_add=True)
    active_app = models.CharField(max_length=255)
    idle_time_seconds = models.FloatField(default=0.0)
    app_switch_rate = models.FloatField(default=0.0)
    keyword_score = models.FloatField(default=0.0)
    focus_probability = models.FloatField(default=0.0)
    distraction_probability = models.FloatField(default=0.0)
    extracted_keywords = models.JSONField(default=list, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]

class FocusScoreLog(models.Model):
    timestamp = models.DateTimeField(auto_now_add=True)
    score = models.FloatField()
    smoothed_score = models.FloatField()

    class Meta:
        ordering = ["-timestamp"]


class BrowserBlockConfig(models.Model):
    blocked_keywords = models.JSONField(default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
