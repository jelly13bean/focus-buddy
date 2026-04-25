from django.db import models
class InterventionLog(models.Model):
    timestamp=models.DateTimeField(auto_now_add=True)
    intervention_type=models.CharField(max_length=100)
    message=models.CharField(max_length=255)
    triggered_score=models.FloatField(default=0.0)
    details=models.JSONField(default=dict,blank=True)
    class Meta:
        ordering=["-timestamp"]
