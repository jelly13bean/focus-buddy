from django.conf import settings
from monitoring.models import FocusScoreLog
def build_feature_vector(payload):
    return {"keyword_score": float(payload.get("keyword_score",0.0)),"app_switch_rate": float(payload.get("app_switch_rate",0.0)),"idle_time_seconds": float(payload.get("idle_time_seconds",0.0))}
def calculate_focus_score(distraction_probability):
    raw=max(0.0,min(100.0,(1-float(distraction_probability))*100.0)); window=int(settings.FOCUS_GUARDIAN.get("rolling_window",10)); recent=list(FocusScoreLog.objects.values_list("score",flat=True)[:max(window-1,0)]); vals=[raw]+recent; smooth=sum(vals)/len(vals) if vals else raw; return round(raw,2),round(smooth,2)
