from rest_framework import serializers
from .models import InterventionLog
class InterventionLogSerializer(serializers.ModelSerializer):
    class Meta:
        model=InterventionLog
        fields="__all__"
