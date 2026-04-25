from rest_framework import serializers
from .models import ActivityLog, FocusScoreLog, DistractionApp
class ActivityLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityLog
        fields = "__all__"
class FocusScoreLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = FocusScoreLog
        fields = "__all__"


class DistractionAppSerializer(serializers.ModelSerializer):
    def validate_name(self, value):
        normalized = str(value).strip().lower()
        if not normalized:
            raise serializers.ValidationError("App name is required.")
        qs = DistractionApp.objects.filter(name__iexact=normalized)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("This app already exists (case-insensitive match).")
        return normalized

    def validate_category(self, value):
        normalized = str(value).strip().lower()
        return normalized or "general"

    class Meta:
        model = DistractionApp
        fields = "__all__"
