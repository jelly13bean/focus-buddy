<div align="center">

# Focus Guardian

**An AI-powered, privacy-first distraction detection and focus enforcement system.**

Real-time screen monitoring, OCR keyword scoring, Random Forest classification, explainable AI (XAI) verdicts, adaptive interventions, a Pomodoro & study dashboard, and a synced Chrome blocker extension — all running locally on your machine.

<p>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" /></a>
  <a href="https://www.djangoproject.com/"><img src="https://img.shields.io/badge/Django-5.1.6-092E20?style=for-the-badge&logo=django&logoColor=white" alt="Django 5.1.6" /></a>
  <a href="https://www.django-rest-framework.org/"><img src="https://img.shields.io/badge/DRF-3.15.2-A30000?style=for-the-badge&logo=django&logoColor=white" alt="DRF 3.15.2" /></a>
  <a href="https://scikit-learn.org/"><img src="https://img.shields.io/badge/scikit--learn-1.5.2-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" alt="scikit-learn 1.5.2" /></a>
  <a href="https://developer.chrome.com/docs/extensions/"><img src="https://img.shields.io/badge/Chrome_Extension-MV3-4285F4?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Chrome Extension MV3" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-GPLv3-blue?style=for-the-badge" alt="License GPLv3" /></a>
</p>

<p>
  <img src="https://img.shields.io/badge/ML_Accuracy-91.25%25-6f42c1?style=flat-square" alt="ML Accuracy 91.25%" />
  <img src="https://img.shields.io/badge/AUC--ROC-0.9643-2ea44f?style=flat-square" alt="AUC-ROC 0.9643" />
  <img src="https://img.shields.io/badge/5--Fold_CV-93.4%25-0969da?style=flat-square" alt="5-Fold CV 93.4%" />
  <img src="https://img.shields.io/badge/Storage-Local_SQLite-lightgrey?style=flat-square" alt="Local SQLite" />
  <img src="https://img.shields.io/badge/Screenshots-Never_Saved-success?style=flat-square" alt="Screenshots Never Saved" />
</p>

<p>
  <a href="#features">Features</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#ml-performance--explainability">ML Benchmarks</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#api-reference">API Reference</a> ·
  <a href="#browser-extension">Browser Extension</a> ·
  <a href="#project-structure">Structure</a>
</p>

</div>

---

## Overview

Static site blockers fail because they lack context — watching a coding tutorial on YouTube is not the same as doomscrolling reels. **Focus Guardian** bridges that gap by combining:

1. **Live behavioral telemetry** — active window title, idle time, and rolling app-switching rate.
2. **In-memory OCR keyword analysis** — extracts text from screenshots via `pytesseract` (never persisted to disk).
3. **Hybrid classification** — a `RandomForestClassifier` paired with explicit distraction app/keyword rules.
4. **Smoothed focus scoring & throttled nudges** — a rolling window average avoids jittery alerts, while cooldown guards prevent notification fatigue.
5. **Explainable AI (XAI)** — every score update breaks down *why* the model scored it that way across keyword content, idle time, and app switching.

> [!NOTE]
> The repository root contains this overview and the `LICENSE`. The full application lives inside [`focus_guardian/`](focus_guardian/). See [`focus_guardian/docs/ARCHITECTURE.md`](focus_guardian/docs/ARCHITECTURE.md) and [`focus_guardian/docs/DEMO_GUIDE.md`](focus_guardian/docs/DEMO_GUIDE.md) for deep-dive module notes and a classroom demo script.

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
  - [System Architecture](#system-architecture)
  - [Real-Time Monitoring Sequence](#real-time-monitoring-sequence)
  - [ML Scoring & Intervention Decision Flow](#ml-scoring--intervention-decision-flow)
  - [Browser Extension Blocking Flow](#browser-extension-blocking-flow)
  - [Database Schema](#database-schema)
- [ML Performance & Explainability](#ml-performance--explainability)
  - [Model Comparison](#model-comparison)
  - [Evaluation & SHAP Charts](#evaluation--shap-charts)
  - [Training & Evaluation Pipeline](#training--evaluation-pipeline)
- [Dashboard Tour](#dashboard-tour)
- [Quick Start](#quick-start)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Running the App](#running-the-app)
  - [Demo Replay Mode](#demo-replay-mode)
- [Browser Extension](#browser-extension)
- [CLI Reference](#cli-reference)
- [Configuration](#configuration)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Privacy & Network Behavior](#privacy--network-behavior)
- [Tech Stack](#tech-stack)
- [Roadmap](#roadmap)
- [License](#license)

---

## Features

| Category | Capability | Implementation |
| --- | --- | --- |
| **Screen Monitoring** | Captures the primary display every 8 seconds in memory | `mss` + `opencv-python` grayscale conversion |
| **OCR Text Analysis** | Thresholds captured frame and scores study vs. distraction tokens | Otsu binary thresholding + `pytesseract` |
| **Window & Idle Signals** | Tracks active window title, idle seconds, and 20-sample switch rate | `pywin32` (Windows), `xdotool`/`xprintidle` (Linux), `osascript`/`ioreg` (macOS) |
| **Hybrid ML Classifier** | Predicts focus vs. distraction probability with heuristic fallback | `RandomForestClassifier` (91.25% acc) + rule boost (`+0.25`) |
| **Rolling Score Smoothing** | Converts distraction probability into a stable 0–100 focus score | Rolling window average (`rolling_window = 10`) |
| **XAI Reason Cards** | Explains each focus score across keywords, idle time, and switching | Live dashboard verdict + animated progress bars |
| **Adaptive Interventions** | Throttled alerts when distraction ratio crosses threshold or rule hits | Desktop popup (`tkinter`), optional local window close, dashboard alert |
| **Browser Blocker** | Manifest V3 extension injects overlay & optional tab-close button | Polls `/api/browser-check` every 7s using dashboard blocklist |
| **Study Dashboard** | 4-tab UI with dark/light mode, focus ring, trend & usage charts | Django templates + Chart.js + Tailwind CSS (10s live polling) |
| **Productivity Suite** | Pomodoro timer (`25/5`, `50/10`, `90/15`), study planner, and music player | Persistent `localStorage` state + Spotify/iTunes preview search |
| **Feedback & Retraining** | Label recent logs as focused/distracted, export CSV, retrain & compare | `/api/label-recent-activity` + CLI ML pipeline scripts |

---

## Architecture

### System Architecture

```mermaid
flowchart TB
  subgraph Client["User Machine (Desktop & Browser)"]
    MA["Monitor Agent\n(scripts/monitor_agent.py)"]
    EXT["Chrome Extension (MV3)\n(content.js + background.js)"]
    UI["Dashboard UI\n(dashboard.html + dashboard.js)"]
  end

  subgraph Backend["Django REST Backend (127.0.0.1:8000)"]
    API["Monitoring API Views\n(monitoring/views.py)"]
    ML["MLPredictor\n(RandomForest + Fallback)"]
    RULE["Rule Classifier\n(Apps & Keywords)"]
    SCORE["Scoring Engine\n(Rolling Window N=10)"]
    INT["Intervention Controller\n(Threshold 0.65 / Cooldown 120s)"]
    MUSIC["Music Proxy\n(Spotify / iTunes API)"]
  end

  subgraph Data["Local Storage & Artifacts"]
    DB[("SQLite DB\n(backend/db.sqlite3)")]
    PKL[("focus_model.pkl\n(Trained Model)")]
  end

  MA -->|"POST /api/activity (8s)"| API
  EXT -->|"POST /api/browser-check (7s)"| API
  UI -->|"GET /api/dashboard-data (10s)"| API
  UI -->|"Manage apps & keywords"| API
  UI -->|"GET /api/spotify/tracks"| MUSIC

  API --> ML
  API --> RULE
  PKL --> ML
  ML --> SCORE
  RULE --> SCORE
  SCORE --> INT

  API --> DB
  SCORE --> DB
  INT --> DB
  INT -->|"Popup / Block Signal"| MA
  RULE -->|"should_block + reasons"| EXT
```

### Real-Time Monitoring Sequence

```mermaid
sequenceDiagram
  autonumber
  participant Agent as Monitor Agent
  participant OS as OS / Screen (mss + OCR)
  participant API as Django API (/api/activity)
  participant ML as MLPredictor + Rules
  participant DB as SQLite DB
  participant Int as InterventionController
  participant UI as Dashboard UI

  loop Every 8 seconds (configurable)
    Agent->>OS: Capture screen (in-memory), read active title & idle time
    OS-->>Agent: Grayscale frame, window title, idle seconds
    Agent->>Agent: Run Tesseract OCR, compute keyword_score & app_switch_rate
    Agent->>API: POST /api/activity (telemetry JSON)
    API->>ML: Predict probabilities + match DistractionApp & keywords
    ML-->>API: focus_prob, distraction_prob (+0.25 boost on explicit match)
    API->>DB: Save ActivityLog
    API->>DB: Compute raw & rolling-average score (N=10), save FocusScoreLog
    API->>Int: evaluate(smoothed_score, activity, explicit_distraction)
    alt Ratio >= 0.65 OR explicit match (not in 120s cooldown)
      Int->>DB: Save InterventionLog
      Int-->>API: triggered = true + message + trigger_reasons
    else Within focus bounds or throttled
      Int-->>API: triggered = false
    end
    API-->>Agent: 201 JSON (activity, focus_score, intervention)
    opt triggered == true
      Agent->>OS: Show topmost tkinter alert popup
    end
    opt Local blocker enabled & rule matched (non-protected app)
      Agent->>OS: Close foreground window (WM_CLOSE, Windows)
    end
  end

  loop Every 10 seconds
    UI->>API: GET /api/dashboard-data
    API->>DB: Query recent scores, activities, interventions, apps
    DB-->>API: Latest 120 scores/activities, 25 interventions
    API-->>UI: Dashboard JSON payload
    UI->>UI: Update Focus Ring, XAI card, charts & log cards
  end
```

### ML Scoring & Intervention Decision Flow

```mermaid
flowchart LR
  IN["Screen + Window Telemetry"] --> FV["Feature Vector\nkeyword_score (0-1)\napp_switch_rate (0-1)\nidle_time_seconds"]
  FV --> CHECK{"focus_model.pkl\nloaded?"}
  CHECK -->|"Yes"| RF["RandomForestClassifier\npredict_proba(X)"]
  CHECK -->|"No"| HEU["Heuristic Fallback\n0.5 + 0.35*sw + 0.25*(idle/60) - 0.4*kw"]
  RF --> BOOST{"Active app or\nkeyword match?"}
  HEU --> BOOST
  BOOST -->|"Yes"| ADD["distraction_prob =\nmin(1.0, prob + 0.25)"]
  BOOST -->|"No"| RAW["raw_score =\n(1 - distraction_prob) * 100"]
  ADD --> RAW
  RAW --> ROLL["Rolling Average\n(last N=10 scores)"]
  ROLL --> GATE{"(1 - smooth/100) >= 0.65\nOR explicit_distraction?"}
  GATE -->|"No"| OK["Log Only (Stay Focused)"]
  GATE -->|"Yes"| COOL{"Cooldown elapsed?\n(>= 120s since last)"}
  COOL -->|"No"| THROT["Throttled (Skip Alert)"]
  COOL -->|"Yes"| FIRE["Create InterventionLog\n& Return Trigger Payload"]
```

### Browser Extension Blocking Flow

```mermaid
flowchart LR
  TAB["Open Web Page\n(Chrome / Chromium)"] --> SKIP{"localhost:8000 or\n127.0.0.1:8000?"}
  SKIP -->|"Yes"| ALLOW["Skip Check\n(Avoid Self-Block)"]
  SKIP -->|"No"| EXTRACT["Extract URL, Title,\nHeadings & Body (2200 chars)"]
  EXTRACT --> BG["background.js\n(Every 7s or SPA navigate)"]
  BG --> API["POST /api/browser-check"]
  API --> MATCH{"Matches active DistractionApp\nor BrowserBlockConfig?"}
  MATCH -->|"No"| CLEAR["Remove Overlay if Present"]
  MATCH -->|"Yes"| BLOCK["Inject Full-Screen Overlay\nwith Matched Reasons"]
  BLOCK --> CLOSE["User clicks 'Close This Tab'\n-> FG_CLOSE_TAB"]
```

### Database Schema

```mermaid
erDiagram
  ACTIVITY_LOG {
    int id PK
    datetime timestamp
    string active_app
    float idle_time_seconds
    float app_switch_rate
    float keyword_score
    float focus_probability
    float distraction_probability
    json extracted_keywords
    json metadata
  }

  FOCUS_SCORE_LOG {
    int id PK
    datetime timestamp
    float score
    float smoothed_score
  }

  INTERVENTION_LOG {
    int id PK
    datetime timestamp
    string intervention_type
    string message
    float triggered_score
    json details
  }

  DISTRACTION_APP {
    int id PK
    string name UK
    string category
    bool is_active
    datetime created_at
  }

  BROWSER_BLOCK_CONFIG {
    int id PK
    json blocked_keywords
    datetime updated_at
  }
```

> [!TIP]
> All tables are managed by Django migrations in `focus_guardian/backend/monitoring/` and `focus_guardian/backend/interventions/`. Ground-truth labels for retraining are stored inside `ActivityLog.metadata` (`ground_truth`, `ground_truth_at`, `ground_truth_note`) so no schema changes are required to collect training data.

---

## ML Performance & Explainability

The production model (`focus_guardian/ml_models/focus_model.pkl`) is a **`RandomForestClassifier(n_estimators=180, random_state=42)`** trained on a 320-row dataset (`focus_guardian/datasets/focus_guardian_labeled.csv`) using a 75%/25% stratified split across 3 features:

- `keyword_score` — study vs. distraction relevance from OCR text and window title (`0.0`–`1.0`)
- `app_switch_rate` — rolling frequency of foreground window changes (`0.0`–`1.0`)
- `idle_time_seconds` — seconds since last user input

### Model Comparison

Source: [`focus_guardian/reports/model_comparison.md`](focus_guardian/reports/model_comparison.md) (320 samples · 25% test split · 5-fold cross-validation · distracted-class metrics):

| Model | Accuracy | Precision | Recall | F1 | AUC-ROC | 5-Fold CV Accuracy ± std |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Random Forest (Production)** | **0.9125** | 0.8148 | **0.9167** | **0.8627** | 0.9643 | **0.934 ± 0.023** |
| Gradient Boosting | 0.8875 | 0.7778 | 0.8750 | 0.8235 | 0.9621 | 0.919 ± 0.021 |
| Logistic Regression | 0.9125 | **0.8696** | 0.8333 | 0.8511 | **0.9688** | 0.916 ± 0.032 |

Additional test-set details from [`focus_guardian/reports/model_evaluation.md`](focus_guardian/reports/model_evaluation.md) (`n = 80`):
- **Precision (Focused):** `0.9600` · **Recall (Focused):** `0.9107`
- **Precision (Distracted):** `0.8108` · **Recall (Distracted):** `0.9167`
- **False Positive Rate:** `0.0833` (`2 / 24` — mostly borderline *at-risk* sessions like tutorials with high idle time)
- **Confusion Matrix:** `TP = 51`, `FN = 5`, `FP = 2`, `TN = 22`

### Evaluation & SHAP Charts

| Model Comparison | Confusion Matrix (Random Forest) |
| :---: | :---: |
| ![Model Comparison — Random Forest vs Gradient Boosting vs Logistic Regression](focus_guardian/reports/model_comparison.png) | ![Confusion Matrix — Random Forest](focus_guardian/reports/confusion_matrix.png) |

<p align="center">
  <img src="focus_guardian/reports/shap_summary.png" alt="SHAP Feature Importance — Focus Guardian Random Forest" width="680" />
</p>

> **Reading the SHAP chart:** `keyword_score` contributes the largest mean `|SHAP|` impact (`0.1832`) on distraction probability, followed by `app_switch_rate` (`0.1387`) and `idle_time_seconds` (`0.0871`).

### Training & Evaluation Pipeline

```mermaid
flowchart LR
  ACT["Live ActivityLog\n(SQLite)"] -->|"POST /api/label-recent-activity"| LBL["Labeled Rows\n(metadata.ground_truth = 0 | 1)"]
  LBL --> EXP["export_labeled_dataset.py"]
  EXP --> CSV["datasets/focus_guardian_labeled.csv\n(320 rows)"]
  CSV --> TRN["train_model_from_labeled.py\n(--algo rf | gb)"]
  TRN --> MOD["ml_models/focus_model.pkl"]
  CSV --> CMP["evaluate_before_after.py /\nevaluate_model.py"]
  MOD --> CMP
  CMP --> REP["reports/*.md & *.png"]
```

---

## Dashboard Tour

The web dashboard at `http://127.0.0.1:8000/` features a **Dark / Light theme toggle** (dark mode default), a live **Session Summary Bar** (duration, average focus, nudge count, status badge), auto-refresh status polling every **10 seconds**, and **4 tabs**:

| Tab | Widgets & Controls |
| --- | --- |
| **Overview** | Study Music Player (Spotify / iTunes 30s previews with autoplay), Focus Score SVG Ring, Distraction Risk, Nudges Sent, Current Mode, **XAI Explanation Card** (keyword content, idle time, app switching, plain-English verdict), Focus Trend line chart, App Usage doughnut chart & ranked list |
| **Study** | Performance Insights (deep-work streak, score volatility, recovery time, intervention efficiency, trend badges) + **Pomodoro Timer** with `25/5`, `50/10`, and `90/15` presets & cycle counter |
| **Controls** | **Distraction App Manager** (add/delete tracked apps & categories), **Study Planner** (to-do checklist persisted in `localStorage`), Study Signals summary, and **Browser Block Keywords** editor synced to the Chrome extension |
| **Logs** | Styled Recent Activity feed cards + Intervention Log cards displaying risk score, trigger reasons, matched apps/keywords, and message |

---

## Quick Start

### Prerequisites

- **Python 3.10+**
- **Tesseract OCR** installed on your system:
  - **Windows:** Install from [UB-Mannheim Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) (auto-detected at `C:\Program Files\Tesseract-OCR\tesseract.exe`, or pass `--tesseract-cmd`)
  - **Ubuntu / Debian:** `sudo apt install tesseract-ocr`
  - **Arch Linux:** `sudo pacman -S tesseract`
  - **macOS:** `brew install tesseract`
- **Optional Linux tools** for accurate window titles & idle times: `sudo apt install xdotool xprintidle`

### Installation

```bash
git clone https://github.com/jelly13bean/focus-buddy.git
cd focus-buddy/focus_guardian

python -m venv .venv
```

Activate the virtual environment and install dependencies:

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
- **Linux / macOS (Bash):**
  ```bash
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

### Running the App

#### Option A — One-command launcher (Linux / macOS / Git Bash)

```bash
cd focus_guardian
bash start.sh           # Backend + live monitor agent
bash start.sh --demo    # Also runs scripted demo replay session
```

#### Option B — Manual (recommended on Windows)

**Terminal 1 — Django backend:**
```bash
cd focus_guardian/backend
python manage.py migrate
python manage.py seed_focus_guardian    # Seeds sample logs & default distraction apps
python manage.py runserver
```

**Terminal 2 — Live monitoring agent:**
```bash
cd focus_guardian
python scripts/monitor_agent.py --interval 8 --api-base http://127.0.0.1:8000/api
```

Open **`http://127.0.0.1:8000/`** (or **`http://127.0.0.1:8000/admin/`** for Django Admin).

### Demo Replay Mode

Run a deterministic progression (`Focused` → `At Risk` → `Distracted` → `Focused`) without capturing your real screen:

```bash
cd focus_guardian
python scripts/replay_demo_session.py --api-base http://127.0.0.1:8000/api
```

---

## Browser Extension

The Manifest V3 Chrome/Chromium extension (`focus_guardian/browser_extension/focus_guardian_blocker/`) automatically blocks distracting pages using rules managed in your dashboard.

1. Start the Django backend on `http://127.0.0.1:8000`.
2. Open Chrome and navigate to `chrome://extensions`.
3. Enable **Developer mode**.
4. Click **Load unpacked** and select `focus_guardian/browser_extension/focus_guardian_blocker/`.
5. Configure rules in the dashboard **Controls** tab under **Distraction app manager** and **Browser block keywords**.

> [!TIP]
> The extension checks pages every 7 seconds (and on `popstate` / `yt-navigate-finish`) while automatically skipping `localhost:8000` and `127.0.0.1:8000` so it never blocks its own dashboard.

---

## CLI Reference

All scripts live in `focus_guardian/scripts/`:

| Script | Purpose & Key Flags |
| --- | --- |
| `monitor_agent.py` | Main screen capture & OCR loop. Flags: `--interval 8`, `--api-base URL`, `--tesseract-cmd PATH`, `--popup-seconds 5`, `--block-keywords "game,games,gaming"`, `--block-cooldown 25`, `--disable-local-block` |
| `replay_demo_session.py` | Replays deterministic scenario JSON (`reports/demo_scenario.json`, auto-created if missing). Flags: `--api-base URL`, `--scenario PATH`, `--timeout 10.0` |
| `export_labeled_dataset.py` | Exports SQLite `ActivityLog` rows to CSV. Flags: `--db PATH`, `--out PATH`, `--require-label` |
| `train_model_from_labeled.py` | Trains Random Forest (`rf`) or Gradient Boosting (`gb`) on labeled CSV. Flags: `--dataset PATH`, `--model-out PATH`, `--algo rf\|gb`, `--seed 42` |
| `evaluate_before_after.py` | Benchmarks baseline model vs. retrained RF/GB models and writes report. Flags: `--dataset PATH`, `--seed 42` |
| `evaluate_model.py` | Evaluates RF & GB classifiers and emits precision, recall, FPR & focus-score stability. Flags: `--test-size 0.3`, `--seed 42` |

Example retraining workflow:

```bash
cd focus_guardian

# 1. Export only labeled rows from SQLite
python scripts/export_labeled_dataset.py --require-label

# 2. Retrain Random Forest model
python scripts/train_model_from_labeled.py \
  --dataset datasets/focus_guardian_labeled.csv \
  --model-out ml_models/focus_model.pkl \
  --algo rf

# 3. Compare baseline vs. retrained performance
python scripts/evaluate_before_after.py --dataset datasets/focus_guardian_labeled.csv
```

> **Note on `monitor_agent.py` safety guard:** On Windows, local window closing (`WM_CLOSE`) skips protected windows whose titles include `focus guardian`, `visual studio code`, `vscode`, `cursor`, `pycharm`, or `terminal`. Use `--disable-local-block` for alert-only mode.

---

## Configuration

### Backend settings (`focus_guardian/backend/focus_guardian/settings.py`)

| Setting (`FOCUS_GUARDIAN`) | Default | Description |
| --- | --- | --- |
| `rolling_window` | `10` | Number of recent raw scores averaged for `smoothed_score` |
| `distraction_threshold` | `0.65` | Trigger nudge when `1 - smoothed_score / 100 >= 0.65` (i.e. score ≤ 35) |
| `warning_cooldown_seconds` | `120` | Minimum seconds between automatic interventions |
| `website_block_simulation` | `True` | Sets intervention action metadata to `censor_overlay` vs. `friendly_prompt` |
| `model_path` | `ml_models/focus_model.pkl` | Path to pickled classifier (falls back to heuristic if absent) |

### Optional Environment Variables (Study Music Player)

| Variable | Purpose |
| --- | --- |
| `SPOTIFY_CLIENT_ID` | Spotify Web API client ID for `/api/spotify/tracks` |
| `SPOTIFY_CLIENT_SECRET` | Spotify Web API client secret for client-credentials auth |

When Spotify credentials are not set (or return no playable previews), the endpoint seamlessly falls back to the public **iTunes Search API**.

---

## API Reference

Base URL: `http://127.0.0.1:8000/api` (note: routes are registered **without** trailing slashes).

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/activity` | List the latest 50 `ActivityLog` records |
| `POST` | `/api/activity` | Submit telemetry snapshot, run ML + rules, update score, evaluate intervention |
| `GET` | `/api/focus-score` | Retrieve the latest raw and smoothed focus score |
| `GET` | `/api/intervention` | List the latest 30 `InterventionLog` entries |
| `POST` | `/api/intervention` | Log a manual intervention (`{"reason": "..."}`) |
| `GET` | `/api/dashboard-data` | Combined payload (120 scores, 25 activities, app usage, avg risk, 25 interventions, active apps) |
| `GET` / `POST` | `/api/distraction-apps` | List all or create a distraction app (`name`, `category`, `is_active`) |
| `DELETE` | `/api/distraction-apps/<id>` | Delete a configured distraction app by ID |
| `GET` / `POST` | `/api/browser-block-config` | Get or replace `blocked_keywords` synced to the Chrome extension |
| `POST` | `/api/browser-check` | Evaluate browser `{url, title, text}` against apps & keywords |
| `POST` | `/api/label-recent-activity` | Attach ground-truth labels (`label`: `0\|1`, `minutes`: `1..30` or `rows`: `1..500`, `note`) |
| `GET` | `/api/spotify/tracks` | Search study music previews (`?q=lofi+study&limit=12`) via Spotify or iTunes fallback |

<details>
<summary><b>Sample JSON Payloads</b></summary>

#### `POST /api/activity` — Request
```json
{
  "active_app": "Visual Studio Code - backend/views.py",
  "idle_time_seconds": 2.0,
  "app_switch_rate": 0.08,
  "keyword_score": 0.93,
  "extracted_keywords": ["python", "study", "project", "django"],
  "metadata": {
    "cpu_percent": 14.2
  }
}
```

#### `POST /api/activity` — Response (`201 Created`)
```json
{
  "activity": {
    "id": 42,
    "active_app": "Visual Studio Code - backend/views.py",
    "focus_probability": 0.912,
    "distraction_probability": 0.088,
    "metadata": {
      "classification": {
        "is_distracted": false,
        "matched_apps": [],
        "matched_keywords": []
      }
    }
  },
  "focus_score": {
    "raw": 91.2,
    "smoothed": 87.45
  },
  "intervention": {
    "triggered": false
  }
}
```

#### `POST /api/browser-check` — Response (`200 OK`)
```json
{
  "should_block": true,
  "reason": "keyword_match",
  "matched_apps": [],
  "matched_keywords": ["valorant"],
  "message": "This page is blocked by Focus Guardian. Back to study mode."
}
```

</details>

---

## Project Structure

```text
focus-buddy/
├── LICENSE                                         # GNU GPL v3.0
├── README.md                                       # Project overview & documentation
└── focus_guardian/
    ├── README.md                                   # App-specific quick reference
    ├── requirements.txt                            # Python dependencies
    ├── start.sh                                    # One-command launcher (Bash)
    ├── backend/                                    # Django 5 + DRF backend
    │   ├── manage.py
    │   ├── focus_guardian/                         # settings.py, urls.py, wsgi/asgi
    │   ├── monitoring/                             # Models, serializers, views & API routes
    │   ├── analytics_engine/                       # Feature vector & rolling focus scoring
    │   ├── ml_engine/                              # MLPredictor (RandomForest + fallback)
    │   ├── interventions/                          # InterventionLog + throttled controller
    │   └── frontend/                               # Dashboard view + seed_focus_guardian command
    ├── browser_extension/
    │   └── focus_guardian_blocker/                 # Chrome MV3 blocker extension
    │       ├── manifest.json
    │       ├── background.js
    │       ├── content.js
    │       └── README.md
    ├── datasets/
    │   └── focus_guardian_labeled.csv              # 320-row labeled training dataset
    ├── docs/
    │   ├── ARCHITECTURE.md                         # Module notes & privacy model
    │   └── DEMO_GUIDE.md                           # 8–10 minute walkthrough script
    ├── frontend/
    │   ├── templates/frontend/dashboard.html       # 4-tab live dashboard
    │   └── static/frontend/{css,js,img}/           # Styles, Chart.js logic & assets
    ├── ml_models/
    │   └── focus_model.pkl                         # Production Random Forest model
    ├── reports/
    │   ├── model_comparison.md / .png              # RF vs GB vs Logistic Regression
    │   ├── confusion_matrix.png                    # Random Forest test-set matrix (n=80)
    │   ├── shap_summary.png                        # SHAP feature importance plot
    │   ├── model_evaluation.md                     # Detailed evaluation metrics
    │   └── real_evaluation_before_after.md         # Baseline vs. retrained comparison
    └── scripts/
        ├── monitor_agent.py                        # Live screen capture, OCR & blocker loop
        ├── replay_demo_session.py                  # Scripted demo playback
        ├── export_labeled_dataset.py               # SQLite -> labeled CSV exporter
        ├── train_model_from_labeled.py             # Train RF / GB classifier
        ├── evaluate_before_after.py                # Baseline vs. retrained benchmark
        └── evaluate_model.py                       # Precision/recall/FPR/stability evaluator
```

---

## Privacy & Network Behavior

- **Screenshots are never saved to disk** — captured frames live strictly in memory for OCR text extraction and are immediately discarded.
- **All telemetry stays local** — activity logs, focus scores, blocklists, and interventions are stored only in `focus_guardian/backend/db.sqlite3`.
- **Browser extension checks stay local** — `content.js` only posts page signals to your local `http://127.0.0.1:8000/api/browser-check` server.
- **External requests are limited to optional UI/media features:**
  - The Study Music Player queries the Spotify Web API (if credentials are configured) or the public iTunes Search API for 30-second previews.
  - The dashboard template loads styling/chart libraries (Tailwind CSS, Chart.js, Font Awesome, Quicksand font) from public CDNs.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Backend & API** | Python 3.10+, Django 5.1.6, Django REST Framework 3.15.2, SQLite |
| **ML & Data** | scikit-learn 1.5.2, NumPy 2.1.3, pandas 2.2.3, SHAP (offline analysis) |
| **Computer Vision & OS** | `mss`, OpenCV (`opencv-python`), `pytesseract`, `psutil`, `pywin32` (Windows), `xdotool` / `xprintidle` (Linux), `osascript` / `ioreg` (macOS) |
| **Frontend & Extension** | HTML5, CSS3, Vanilla JS, Chart.js, Tailwind CSS, Font Awesome, Chrome Extensions MV3 |

---

## Roadmap

- [ ] Expand labeled dataset with multi-user, multi-day real study sessions
- [ ] Add automated pytest / Django unit tests for scoring, throttling, and API contracts
- [ ] Bundle frontend CDN assets locally for 100% offline dashboard support
- [ ] Expose an environment-configurable production `SECRET_KEY` and `DEBUG` flag
- [ ] Add per-session CSV/JSON analytics export from the dashboard
- [ ] Support browser extension popups for instant pause/snooze controls

---

## License

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)** — see the [LICENSE](LICENSE) file for details.

<div align="center">

<br />

*Stay focused, take calm breaks, and build momentum.*

[Back to top](#focus-guardian)

</div>
