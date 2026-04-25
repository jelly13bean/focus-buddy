from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from .models import InterventionLog
from .serializers import InterventionLogSerializer

class InterventionController:
    def __init__(self):
        cfg=settings.FOCUS_GUARDIAN
        self.distraction_threshold=float(cfg.get("distraction_threshold",0.65))
        self.warning_cooldown_seconds=int(cfg.get("warning_cooldown_seconds",120))
        self.website_block_simulation=bool(cfg.get("website_block_simulation",True))
    def _should_throttle(self):
        last=InterventionLog.objects.first()
        if not last:
            return False
        return timezone.now()-last.timestamp < timedelta(seconds=self.warning_cooldown_seconds)
    def evaluate(
        self,
        smoothed_score,
        latest_activity,
        explicit_distraction=False,
        matched_apps=None,
        matched_keywords=None,
    ):
        matched_apps = matched_apps or []
        matched_keywords = matched_keywords or []
        ratio=1.0-(float(smoothed_score)/100.0)
        should_trigger = ratio >= self.distraction_threshold or explicit_distraction
        if not should_trigger or self._should_throttle():
            return {"triggered": False}
        action = "censor_overlay" if self.website_block_simulation else "friendly_prompt"
        message = (
            "Hey cutie, this looks distracting. "
            "Let's hop back to study mode for a few minutes."
        )
        log=InterventionLog.objects.create(
            intervention_type="popup_warning",
            message=message,
            triggered_score=smoothed_score,
            details={
                "simulate_website_block": self.website_block_simulation,
                "action": action,
                "active_app": latest_activity.active_app,
                "distraction_probability": latest_activity.distraction_probability,
                "trigger_ratio": round(ratio, 4),
                "threshold": self.distraction_threshold,
                "explicit_distraction": bool(explicit_distraction),
                "trigger_reasons": [
                    reason
                    for reason, enabled in (
                        ("threshold_crossed", ratio >= self.distraction_threshold),
                        ("explicit_distraction_signal", explicit_distraction),
                    )
                    if enabled
                ],
                "matched_apps": matched_apps,
                "matched_keywords": matched_keywords,
            },
        )
        return {"triggered": True, "intervention": InterventionLogSerializer(log).data}
    def log_manual_intervention(self, reason):
        log=InterventionLog.objects.create(intervention_type="manual",message="Manual intervention requested",triggered_score=0.0,details={"reason": reason})
        return InterventionLogSerializer(log).data
    def get_recent_logs(self, limit=25):
        return InterventionLogSerializer(InterventionLog.objects.all()[:limit], many=True).data
