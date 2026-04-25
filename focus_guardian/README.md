# Focus Guardian 🛡️

> **An AI-powered distraction detection and focus enforcement system.**  
> Monitors your screen in real-time, classifies focus state using a trained ML classifier, and delivers adaptive interventions — all explained by a built-in XAI engine.

---

## Features

| Category | What it does |
|---|---|
| 🖥️ **Screen Monitoring** | Captures screenshots every 8s using `mss` (never written to disk) |
| 🔍 **OCR Analysis** | Extracts visible text via `pytesseract` for keyword relevance scoring |
| 🤖 **ML Classifier** | Random Forest trained on 320 realistic samples — 91.25% accuracy |
| 📈 **EWMA Smoothing** | Exponential weighted moving average prevents jittery score updates |
| 💡 **XAI Explanations** | Per-inference reason cards: *why* your focus score is what it is |
| 🔔 **Interventions** | Throttled nudges triggered when distraction is sustained (≥5 min cooldown) |
| 📊 **Live Dashboard** | Focus ring, trend chart, session analytics, styled log cards |
| ⏱️ **Pomodoro Timer** | 25/50/90-minute presets with auto-cycle |
| 🎵 **Study Music** | Spotify/iTunes 30s preview player built into dashboard |
| 🌐 **Browser Extension** | Keyword-based tab blocking synced to backend blocklist |

---

## Project Structure

```
focus_guardian/
├── backend/                    # Django REST backend
│   ├── analytics_engine/       # Advanced session metrics
│   ├── interventions/          # Intervention model + controller
│   ├── ml_engine/              # MLPredictor service
│   ├── monitoring/             # Activity logging, focus scoring, APIs
│   └── frontend/               # Dashboard view + seed command
├── browser_extension/          # Chrome/Chromium blocker extension
├── datasets/
│   └── focus_guardian_labeled.csv   # 320-row realistic training dataset
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DEMO_GUIDE.md
│   └── synopsis.pdf
├── frontend/                   # Static assets + dashboard template
│   ├── static/frontend/{css,js,img}/
│   └── templates/frontend/dashboard.html
├── ml_models/
│   └── focus_model.pkl         # Trained RandomForest (91.25% accuracy)
├── reports/
│   ├── model_evaluation.md
│   └── real_evaluation_before_after.md
└── scripts/
    ├── monitor_agent.py             # Main screen capture loop
    ├── generate_believable_dataset.py
    ├── train_model_from_labeled.py
    ├── evaluate_model.py
    └── replay_demo_session.py       # Controlled demo playback
```

---

## Setup

### Prerequisites

```bash
# Python 3.10+
python --version

# Tesseract OCR engine
sudo apt install tesseract-ocr          # Ubuntu/Debian
sudo pacman -S tesseract                # Arch
brew install tesseract                  # macOS

# Optional (improves signal quality on Linux)
sudo apt install xdotool xprintidle
```

### Install

```bash
git clone <your-repo-url>
cd focus_guardian

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

## Running the App

### 1 — Start the backend

```bash
cd backend
python manage.py migrate
python manage.py seed_focus_guardian   # loads initial distraction apps
python manage.py runserver
```

Open **http://127.0.0.1:8000/** in your browser.

### 2 — Start the monitoring agent

In a second terminal:

```bash
source .venv/bin/activate
python scripts/monitor_agent.py --interval 8 --api-base http://127.0.0.1:8000/api
```

The dashboard will start updating live within 8–10 seconds.

### 3 — (Optional) Run the demo replay

For a controlled classroom demo without needing your actual screen:

```bash
source .venv/bin/activate
python scripts/replay_demo_session.py --api-base http://127.0.0.1:8000/api
```

This sends a scripted sequence of focused → at-risk → distracted events.

---

## ML Pipeline

### Regenerate dataset + retrain

```bash
source .venv/bin/activate

# Generate a fresh 320-row realistic dataset
python scripts/generate_believable_dataset.py

# Train (outputs ml_models/focus_model.pkl)
python scripts/train_model_from_labeled.py \
  --dataset datasets/focus_guardian_labeled.csv \
  --model-out ml_models/focus_model.pkl \
  --algo rf

# Evaluate
python scripts/evaluate_model.py
```

### Current model performance

| Metric | Value |
|---|---|
| Accuracy | **91.25%** |
| Precision (focused) | 0.96 |
| Precision (distracted) | 0.81 |
| Recall (avg) | 0.91 |
| False Positive Rate | 8.3% |

Features: `keyword_score`, `app_switch_rate`, `idle_time_seconds`  
Algorithm: `RandomForestClassifier(n_estimators=180)`

---

## Browser Extension

1. Open Chrome → `chrome://extensions/`
2. Enable **Developer mode**
3. Click **Load unpacked** → select `browser_extension/focus_guardian_blocker/`

The extension reads your blocked keyword list from the backend (`/api/browser-block-config`) and suppresses matching tabs.

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/activity/` | Submit a monitoring snapshot |
| `GET` | `/api/focus-score/` | Latest smoothed focus score |
| `GET` | `/api/dashboard-data/` | Full dashboard payload |
| `GET/POST` | `/api/distraction-apps/` | Manage distraction app list |
| `GET/POST` | `/api/browser-block-config/` | Manage browser block keywords |
| `POST` | `/api/browser-check/` | Browser extension check endpoint |
| `GET` | `/api/spotify/tracks/` | Study music search proxy |

---

## Privacy

- Screenshots are **never written to disk** — only extracted text metadata is processed.
- All data is stored locally in SQLite (`backend/db.sqlite3`).
- No data leaves your machine.

---

## Tech Stack

`Python 3.12` · `Django 5` · `scikit-learn` · `pytesseract` · `mss` · `Chart.js` · `Tailwind CSS` · `SQLite`

---
