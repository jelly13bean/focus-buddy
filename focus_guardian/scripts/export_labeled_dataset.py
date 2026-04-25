import argparse
import json
import sqlite3
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "backend" / "db.sqlite3"
OUT_DIR = ROOT / "datasets"


def main():
    parser = argparse.ArgumentParser(description="Export labeled ActivityLog rows into a training CSV.")
    parser.add_argument("--db", default=str(DB_PATH), help="Path to backend db.sqlite3")
    parser.add_argument("--out", default=str(OUT_DIR / "focus_guardian_labeled.csv"), help="Output CSV path")
    parser.add_argument("--require-label", action="store_true", help="Only export rows that have ground_truth label")
    args = parser.parse_args()

    db_path = Path(args.db)
    if not db_path.exists():
        raise FileNotFoundError(f"SQLite DB not found: {db_path}")

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT
          timestamp,
          active_app,
          idle_time_seconds,
          app_switch_rate,
          keyword_score,
          focus_probability,
          distraction_probability,
          extracted_keywords,
          metadata
        FROM monitoring_activitylog
        ORDER BY timestamp ASC
        """
    ).fetchall()
    conn.close()

    exported = []
    for row in rows:
        metadata_raw = row["metadata"] or "{}"
        try:
            meta = json.loads(metadata_raw) if isinstance(metadata_raw, str) else (metadata_raw or {})
        except Exception:
            meta = {}
        gt = meta.get("ground_truth")
        if args.require_label and gt not in (0, 1, "0", "1", True, False):
            continue
        label = None
        if gt in (0, 1):
            label = int(gt)
        elif str(gt).lower() in {"0", "1"}:
            label = int(str(gt))
        elif str(gt).lower() in {"true", "false"}:
            label = 1 if str(gt).lower() == "true" else 0

        exported.append(
            {
                "timestamp": row["timestamp"],
                "active_app": row["active_app"],
                "idle_time_seconds": float(row["idle_time_seconds"] or 0.0),
                "app_switch_rate": float(row["app_switch_rate"] or 0.0),
                "keyword_score": float(row["keyword_score"] or 0.0),
                "focus_probability": float(row["focus_probability"] or 0.0),
                "distraction_probability": float(row["distraction_probability"] or 0.0),
                "ground_truth": label,
                "ground_truth_note": meta.get("ground_truth_note"),
            }
        )

    df = pd.DataFrame(exported)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    labeled = int(df["ground_truth"].notna().sum()) if "ground_truth" in df.columns and len(df) else 0
    print(f"Wrote {out_path}")
    print(f"Rows: {len(df)} | Labeled: {labeled}")


if __name__ == "__main__":
    main()
