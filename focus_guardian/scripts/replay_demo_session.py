import argparse
import json
import time
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCENARIO_PATH = ROOT / "reports" / "demo_scenario.json"


DEFAULT_SCENARIO = [
    {
        "name": "Focused coding sprint",
        "delay_seconds": 2,
        "payload": {
            "active_app": "Visual Studio Code - backend/views.py",
            "idle_time_seconds": 2.0,
            "app_switch_rate": 0.08,
            "keyword_score": 0.93,
            "extracted_keywords": ["python", "study", "project", "django"],
            "metadata": {"source": "demo_replay", "segment": "focused"},
        },
    },
    {
        "name": "Mild context switching",
        "delay_seconds": 2,
        "payload": {
            "active_app": "Chrome - Python docs and StackOverflow",
            "idle_time_seconds": 6.0,
            "app_switch_rate": 0.35,
            "keyword_score": 0.62,
            "extracted_keywords": ["docs", "python", "research"],
            "metadata": {"source": "demo_replay", "segment": "at_risk"},
        },
    },
    {
        "name": "Distracting video feed",
        "delay_seconds": 2,
        "payload": {
            "active_app": "YouTube Shorts - random reels",
            "idle_time_seconds": 20.0,
            "app_switch_rate": 0.56,
            "keyword_score": 0.22,
            "extracted_keywords": ["youtube", "reels", "game"],
            "metadata": {"source": "demo_replay", "segment": "distracted"},
        },
    },
    {
        "name": "Recovery to study mode",
        "delay_seconds": 2,
        "payload": {
            "active_app": "PyCharm - train_model.py",
            "idle_time_seconds": 4.0,
            "app_switch_rate": 0.15,
            "keyword_score": 0.9,
            "extracted_keywords": ["assignment", "code", "focus", "study"],
            "metadata": {"source": "demo_replay", "segment": "recovered"},
        },
    },
]


def load_or_create_scenario(path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(DEFAULT_SCENARIO, indent=2), encoding="utf-8")
    return DEFAULT_SCENARIO


def main():
    parser = argparse.ArgumentParser(description="Replay deterministic Focus Guardian activity events for demos.")
    parser.add_argument("--api-base", default="http://127.0.0.1:8000/api", help="Backend API base URL.")
    parser.add_argument("--scenario", default=str(DEFAULT_SCENARIO_PATH), help="Path to scenario JSON file.")
    parser.add_argument("--timeout", type=float, default=10.0, help="HTTP timeout in seconds.")
    args = parser.parse_args()

    scenario_path = Path(args.scenario)
    scenario = load_or_create_scenario(scenario_path)
    print(f"Loaded {len(scenario)} scenario events from {scenario_path}")

    for idx, event in enumerate(scenario, start=1):
        name = event.get("name") or f"Event #{idx}"
        delay = float(event.get("delay_seconds", 2))
        payload = event.get("payload") or {}
        response = requests.post(f"{args.api_base}/activity", json=payload, timeout=args.timeout)
        response.raise_for_status()
        body = response.json()
        focus = body.get("focus_score", {}).get("smoothed", 0)
        intervention = bool((body.get("intervention") or {}).get("triggered"))
        print(f"[{idx}/{len(scenario)}] {name} -> focus={focus:.2f} intervention={intervention}")
        time.sleep(max(0.0, delay))

    print("Demo replay completed.")


if __name__ == "__main__":
    main()
