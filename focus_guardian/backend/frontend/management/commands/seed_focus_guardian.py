from django.core.management.base import BaseCommand
from monitoring.models import ActivityLog, FocusScoreLog, DistractionApp
from interventions.models import InterventionLog

class Command(BaseCommand):
    help="Seed sample data"
    def handle(self,*args,**kwargs):
        if ActivityLog.objects.exists():
            self.stdout.write("Data already exists; skipping.")
            return
        sample=[("Code.exe",3,0.05,0.9,0.1),("Docs.pdf",7,0.1,0.75,0.25),("YouTube",22,0.4,0.25,0.75),("VSCode",2,0.08,0.88,0.12)]
        for app,idle,switch_rate,focus,distract in sample:
            ActivityLog.objects.create(active_app=app,idle_time_seconds=idle,app_switch_rate=switch_rate,keyword_score=focus,focus_probability=focus,distraction_probability=distract,extracted_keywords=["task","project"],metadata={"seed":True})
            raw=max(0.0,min(100.0,(1-distract)*100.0))
            FocusScoreLog.objects.create(score=raw,smoothed_score=raw)
        InterventionLog.objects.create(intervention_type="popup_warning",message="Sample warning",triggered_score=36.0,details={"seed":True})
        for name, category in [
            ("YouTube", "video"),
            ("Instagram", "social"),
            ("Steam", "gaming"),
            ("Food Blog", "food"),
        ]:
            DistractionApp.objects.get_or_create(name=name, defaults={"category": category, "is_active": True})
        self.stdout.write(self.style.SUCCESS("Seed complete"))
