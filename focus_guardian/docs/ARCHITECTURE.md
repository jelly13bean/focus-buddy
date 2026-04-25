# Focus Guardian — Architecture

## System Diagram

```mermaid
flowchart TD
  monitorAgent["🖥️ MonitorAgent\n(monitor_agent.py)"] -->|"POST /api/activity/"| activityApi["ActivityAPI\n(monitoring/views.py)"]
  browserExtension["🌐 Browser Extension"] -->|"POST /api/browser-check/"| activityApi

  activityApi --> featureBuilder["Feature Builder\nkeyword_score · idle_time · app_switch_rate"]
  featureBuilder --> mlPredictor["🤖 MLPredictor\n(RandomForest, 91.25% acc)"]
  featureBuilder --> ruleSignal["📋 Rule Classifier\n(app + keyword match)"]
  mlPredictor --> scoringEngine["📊 Scoring Engine\n(EWMA smoothing α=0.3)"]
  ruleSignal --> scoringEngine
  scoringEngine --> interventionCtrl["🔔 InterventionController\n(threshold + throttle)"]
  interventionCtrl --> interventionLog[("InterventionLog")]
  scoringEngine --> activityLog[("ActivityLog")]
  scoringEngine --> focusLog[("FocusScoreLog")]

  activityLog --> dashApi["DashboardDataAPI\n/api/dashboard-data/"]
  focusLog --> dashApi
  interventionLog --> dashApi

  dashApi --> dashUI["🎨 Dashboard UI\n(dashboard.js)"]
  dashUI --> focusRing["Focus Score Ring\n(SVG gauge)"]
  dashUI --> xaiCard["XAI Explanation Card\n(keyword · idle · switching)"]
  dashUI --> sessionBar["Session Summary Bar"]
  dashUI --> trendChart["Focus Trend Chart"]
  dashUI --> logCards["Styled Log Cards"]
```

## Core Modules

| Module | File | Responsibility |
|---|---|---|
| Monitor Agent | `scripts/monitor_agent.py` | Screen capture (mss), OCR (pytesseract), feature extraction, POST to API |
| Activity API | `backend/monitoring/views.py` | Ingestion, classification, ML inference, EWMA, intervention trigger |
| ML Predictor | `backend/ml_engine/services.py` | Load pickle model, `predict_proba()`, heuristic fallback |
| Scoring Engine | `backend/analytics_engine/scoring.py` | Raw → smoothed focus score |
| Intervention Controller | `backend/interventions/services.py` | Threshold check, throttle guard, message dispatch |
| Dashboard JS | `frontend/static/frontend/js/dashboard.js` | Live polling, chart rendering, XAI card, focus ring, log cards |

## ML Pipeline

```
Raw screen data
     │
     ▼
Feature Engineering ──► keyword_score (0–1)
                  ├──► app_switch_rate (0–1)
                  └──► idle_time_seconds (float)
     │
     ▼
RandomForest.predict_proba()  ──► focus_prob, distraction_prob
     │
     ▼
EWMA Smoothing (α=0.3)  ──► smoothed_focus_score (0–100)
     │
     ├──► XAI Engine  ──► reason cards (keyword · idle · switching)
     └──► Intervention Controller  ──► nudge if score < 45
```

## XAI Explainability

Each inference produces three human-readable reason cards displayed on the dashboard:

- **Keyword content** — how study-relevant the OCR text is (0–100%)
- **Idle time** — how long the user has been inactive
- **App switching rate** — frequency of context switches

A plain-English verdict names the active app and explains whether the user is focused, borderline, or distracted.

## Intervention Data Stored Per Event

```json
{
  "distraction_probability": 0.72,
  "threshold": 0.55,
  "trigger_reasons": ["high_distraction_probability", "app_match"],
  "matched_apps": ["instagram"],
  "matched_keywords": ["reels", "youtube"]
}
```

## Privacy Model

- Screenshots are captured in-memory and **never written to disk**
- Only extracted metadata (app name, keyword score, idle time) is persisted
- All storage is local SQLite — no external network calls
