# Focus Guardian

> **An AI-powered, privacy-first distraction detection and focus enforcement system.**
> Monitors your active screen in real time, classifies focus state with a trained Random Forest model plus explicit app/keyword rules, and delivers throttled, explainable interventions through a live dashboard and Chrome extension.

For the full repository overview, architecture diagrams, database ER diagram, and detailed API payloads, see the [root README](../README.md).

---

## Features

| Category | What it does |
| --- | --- |
| **Screen Monitoring** | Captures the primary monitor every 8s in memory via `mss` (never saved to disk) |
| **OCR Analysis** | Thresholds frames with OpenCV and extracts visible text via `pytesseract` |
| **ML Classifier** | `RandomForestClassifier` trained on 320 samples — **91.25% accuracy**, **0.9643 AUC-ROC** |
| **Rolling Smoothing** | 10-sample rolling window average (`rolling_window = 10`) prevents score jitter |
| **XAI Explanations** | Live reason cards covering keyword content, idle time, and app switching |
| **Interventions** | Throttled nudges when distraction ratio `≥ 0.65` or rule matches (`120s` cooldown) |
| **Live Dashboard** | 4-tab UI (`Overview`, `Study`, `Controls`, `Logs`) with dark/light mode & 10s polling |
| **Pomodoro & Planner** | `25/5`, `50/10`, `90/15` presets + persistent study task list |
| **Study Music** | Built-in preview player proxying Spotify API with iTunes Search fallback |
| **Browser Extension** | Chrome MV3 overlay blocker synced to `/api/browser-block-config` |

---

## Architecture Flow

```mermaid
flowchart LR
  A["monitor_agent.py\n(mss + OCR, 8s)"] -->|"POST /api/activity"| B["Django REST API"]
  E["Chrome Extension\n(MV3, 7s)"] -->|"POST /api/browser-check"| B
  B --> C["RandomForest +\nRule Classifier"]
  C --> D["Rolling Score\n(N=10)"]
  D --> F["Intervention\nController"]
  D --> G[("SQLite DB")]
  F --> G
  G -->|"GET /api/dashboard-data (10s)"| H["Dashboard UI"]
```

Deep-dive docs: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · [`docs/DEMO_GUIDE.md`](docs/DEMO_GUIDE.md) · [`browser_extension/focus_guardian_blocker/README.md`](browser_extension/focus_guardian_blocker/README.md)

---

## Setup & Run

### Prerequisites

- Python 3.10+
- Tesseract OCR (`tesseract-ocr` on Ubuntu/Debian, `tesseract` on Arch/macOS, or UB-Mannheim installer on Windows)
- Optional on Linux: `xdotool` and `xprintidle`

### Install

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Run (One Command — Linux / macOS)

```bash
bash start.sh           # Backend + live monitor agent
bash start.sh --demo    # Also runs demo replay session
```

### Run (Manual — Windows / Cross-Platform)

```bash
# Terminal 1 — Backend
cd backend
python manage.py migrate
python manage.py seed_focus_guardian
python manage.py runserver

# Terminal 2 — Live Monitoring Agent
python scripts/monitor_agent.py --interval 8 --api-base http://127.0.0.1:8000/api

# Optional — Deterministic Demo Replay
python scripts/replay_demo_session.py --api-base http://127.0.0.1:8000/api
```

Dashboard: **`http://127.0.0.1:8000/`** · Admin: **`http://127.0.0.1:8000/admin/`**

---

## ML Pipeline & Results

```bash
# Export labeled rows from backend/db.sqlite3
python scripts/export_labeled_dataset.py --require-label

# Train classifier (outputs ml_models/focus_model.pkl)
python scripts/train_model_from_labeled.py \
  --dataset datasets/focus_guardian_labeled.csv \
  --model-out ml_models/focus_model.pkl \
  --algo rf

# Compare baseline vs. retrained models
python scripts/evaluate_before_after.py --dataset datasets/focus_guardian_labeled.csv
```

| Model | Accuracy | Precision | Recall | F1 | AUC-ROC | 5-Fold CV |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Random Forest** | **0.9125** | 0.8148 | **0.9167** | **0.8627** | 0.9643 | **0.934 ± 0.023** |
| Gradient Boosting | 0.8875 | 0.7778 | 0.8750 | 0.8235 | 0.9621 | 0.919 ± 0.021 |
| Logistic Regression | 0.9125 | **0.8696** | 0.8333 | 0.8511 | **0.9688** | 0.916 ± 0.032 |

*Features:* `keyword_score`, `app_switch_rate`, `idle_time_seconds` · *Dataset:* `datasets/focus_guardian_labeled.csv` (320 rows, 75/25 stratified split)

![Model Comparison](reports/model_comparison.png)
![SHAP Feature Importance](reports/shap_summary.png)
![Confusion Matrix](reports/confusion_matrix.png)

---

## API Endpoints

Routes are registered **without** trailing slashes under `/api`:

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` / `POST` | `/api/activity` | List recent 50 logs / submit monitoring snapshot |
| `GET` | `/api/focus-score` | Latest raw & smoothed focus score |
| `GET` / `POST` | `/api/intervention` | List recent 30 interventions / trigger manual log |
| `GET` | `/api/dashboard-data` | Combined live dashboard payload |
| `GET` / `POST` | `/api/distraction-apps` | List or add tracked distraction apps |
| `DELETE` | `/api/distraction-apps/<id>` | Remove a distraction app |
| `GET` / `POST` | `/api/browser-block-config` | Get or save browser block keywords |
| `POST` | `/api/browser-check` | Evaluate browser page signal |
| `POST` | `/api/label-recent-activity` | Attach ground-truth labels (`0` / `1`) for retraining |
| `GET` | `/api/spotify/tracks` | Study music preview search (Spotify / iTunes fallback) |

---

## Privacy

- Screenshots are processed in memory and **never written to disk**.
- Monitoring logs, scores, and rules stay locally in `backend/db.sqlite3`.
- Optional external calls are limited to the Study Music player (Spotify/iTunes) and CDN frontend libraries.

---

## License

Licensed under **GNU GPL v3.0** — see [`../LICENSE`](../LICENSE).
