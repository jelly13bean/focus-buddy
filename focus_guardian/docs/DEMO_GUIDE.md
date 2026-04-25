# Focus Guardian Demo Guide (8-10 minutes)

## 1) Setup (before class)
- Start backend:
  - `cd backend`
  - `python manage.py runserver`
- In a second terminal run monitor (optional for live mode):
  - `python scripts/monitor_agent.py --interval 8 --api-base http://127.0.0.1:8000/api`
- Open dashboard at `http://127.0.0.1:8000/`.

## 2) Deterministic Demo Mode
- Use the replay script to guarantee a stable result:
  - `python scripts/replay_demo_session.py --api-base http://127.0.0.1:8000/api`
- Expected progression in UI:
  - `Focused` -> `At Risk` -> `Distracted` -> `Focused`.
- Intervention table now shows:
  - risk percentage,
  - configured threshold,
  - trigger reason(s),
  - message.

## 3) What to Explain While Demoing
- Why static blockers fail (no context awareness).
- How Focus Guardian combines:
  - OCR keywords,
  - behavior signals,
  - ML probabilities,
  - threshold/rule controller.
- Explainability layer:
  - matched apps/keywords,
  - trigger reason and confidence.
- Privacy:
  - no raw screenshot persistence.

## 4) Metrics Slide / Talking Points
- Run:
  - `python scripts/evaluate_model.py`
- Show `reports/model_evaluation.md` with:
  - precision,
  - recall,
  - false positive rate,
  - focus-score stability.

## 5) Suggested Viva Q&A Anchors
- False positives: mitigated by hybrid ML + explicit app/keyword signals.
- Stability: smoothed score avoids noisy per-frame overreaction.
- Generalization limits: current dataset is small; roadmap includes larger labeled sessions.
- Cross-platform note: Linux/macOS fallbacks are implemented; quality improves with optional OS tools.
