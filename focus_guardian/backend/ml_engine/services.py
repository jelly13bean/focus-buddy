from pathlib import Path
import pickle
from django.conf import settings
class MLPredictor:
    def __init__(self):
        self.model=None
        p=Path(settings.FOCUS_GUARDIAN["model_path"])
        if p.exists():
            with p.open("rb") as f:
                self.model=pickle.load(f)
    def predict(self,features):
        if self.model is None:
            d=min(1.0,max(0.0,0.5+0.35*features["app_switch_rate"]+0.25*(features["idle_time_seconds"]/60.0)-0.4*features["keyword_score"]))
            return {"focus_probability": round(1-d,4), "distraction_probability": round(d,4)}
        X=[[features["keyword_score"],features["app_switch_rate"],features["idle_time_seconds"]]]
        probs=self.model.predict_proba(X)[0]
        return {"focus_probability": round(float(probs[0]),4), "distraction_probability": round(float(probs[1]),4)}
