# Focus Guardian - AI-based Distraction Detection System

Focus Guardian is a desktop-integrated web app that monitors user activity, classifies focus vs distraction using ML, and provides real-time interventions and analytics.

## Features
- Screenshot capture every N seconds (in-memory only)
- OCR with Tesseract and keyword scoring
- Behavior metrics: active app, switching rate, idle time
- ML classifier (Random Forest) for distraction probability
- Focus score (0-100) with rolling average smoothing
- Configurable intervention controller
- Real-time Y2K-themed dashboard

## Setup
```bash
cd focus_guardian
python -m venv .venv
.venv\Scriptsctivate
pip install -r requirements.txt
```

## Run Backend
```bash
cd backend
python manage.py makemigrations
python manage.py migrate
python manage.py seed_focus_guardian
python manage.py runserver
```

## Train Model
```bash
cd ..
python scripts/train_model.py
```

## Run Monitoring Agent
```bash
python scripts/monitor_agent.py --interval 8 --api-base http://127.0.0.1:8000/api
```

## API Endpoints
- GET `/api/focus-score`
- GET/POST `/api/activity`
- GET/POST `/api/intervention`
- GET `/api/dashboard-data`

## Privacy
- Screenshots are never stored on disk.
- Only extracted metadata is persisted in SQLite.
