import argparse
import json
import pickle
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import confusion_matrix, precision_score, recall_score
from sklearn.model_selection import train_test_split


ROOT = Path(__file__).resolve().parent.parent
DATASET_DEFAULT = ROOT / "datasets" / "focus_guardian_labeled.csv"
BASELINE_MODEL = ROOT / "ml_models" / "focus_model.pkl"
REPORT_DIR = ROOT / "reports"
OUT_MD = REPORT_DIR / "real_evaluation_before_after.md"
OUT_JSON = REPORT_DIR / "real_evaluation_before_after.json"
FEATURES = ["keyword_score", "app_switch_rate", "idle_time_seconds"]


def focus_score_stability(distraction_probabilities):
    scores = [round((1.0 - p) * 100.0, 2) for p in distraction_probabilities]
    if len(scores) < 2:
        return 100.0
    deltas = [abs(scores[idx] - scores[idx - 1]) for idx in range(1, len(scores))]
    avg_delta = sum(deltas) / len(deltas)
    return round(max(0.0, 100.0 - avg_delta), 2)


def metric_pack(y_true, y_pred, y_prob):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) else 0.0
    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "false_positive_rate": round(fpr, 4),
        "focus_score_stability": focus_score_stability(list(y_prob)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "support": int(len(y_true)),
    }


def eval_sklearn_model(model, x_test, y_test):
    y_pred = model.predict(x_test)
    y_prob = model.predict_proba(x_test)[:, 1]
    return metric_pack(y_test, y_pred, y_prob)


def main():
    parser = argparse.ArgumentParser(description="Evaluate baseline vs retrained models on labeled dataset.")
    parser.add_argument("--dataset", default=str(DATASET_DEFAULT))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    ds_path = Path(args.dataset)
    if not ds_path.exists():
        raise FileNotFoundError(f"Dataset not found: {ds_path}. Export labeled dataset first.")

    df = pd.read_csv(ds_path)
    df = df[df["ground_truth"].isin([0, 1])].copy()
    if len(df) < 40:
        raise ValueError(f"Not enough labeled rows ({len(df)}). Aim for 100–300.")

    x = df[FEATURES]
    y = df["ground_truth"].astype(int)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, random_state=args.seed, stratify=y
    )

    baseline = None
    if BASELINE_MODEL.exists():
        with BASELINE_MODEL.open("rb") as f:
            baseline = pickle.load(f)

    results = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(ds_path),
        "labeled_rows": int(len(df)),
        "features": FEATURES,
        "seed": args.seed,
        "before_after": {},
    }

    if baseline is not None and hasattr(baseline, "predict_proba"):
        results["before_after"]["baseline_focus_model_pkl"] = eval_sklearn_model(baseline, x_test, y_test)
    else:
        results["before_after"]["baseline_focus_model_pkl"] = {"error": "Baseline model missing or incompatible"}

    rf = RandomForestClassifier(n_estimators=220, random_state=args.seed)
    rf.fit(x_train, y_train)
    results["before_after"]["retrained_random_forest"] = eval_sklearn_model(rf, x_test, y_test)

    gb = GradientBoostingClassifier(random_state=args.seed)
    gb.fit(x_train, y_train)
    results["before_after"]["retrained_gradient_boosting"] = eval_sklearn_model(gb, x_test, y_test)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")

    def row(name, pack):
        if "error" in pack:
            return f"| {name} | - | - | - | - | - |"
        return (
            f"| {name} | {pack['precision']:.4f} | {pack['recall']:.4f} | "
            f"{pack['false_positive_rate']:.4f} | {pack['focus_score_stability']:.2f} | {pack['support']} |"
        )

    lines = [
        "# Focus Guardian: Real Evaluation (Before vs After)",
        "",
        f"- Generated at: `{results['generated_at']}`",
        f"- Dataset: `{results['dataset_path']}`",
        f"- Labeled rows: `{results['labeled_rows']}`",
        "",
        "## Comparison",
        "",
        "| Model | Precision | Recall | False Positive Rate | Focus Score Stability | Support |",
        "| --- | --- | --- | --- | --- | --- |",
        row("Baseline (ml_models/focus_model.pkl)", results["before_after"]["baseline_focus_model_pkl"]),
        row("Retrained RandomForest", results["before_after"]["retrained_random_forest"]),
        row("Retrained GradientBoosting", results["before_after"]["retrained_gradient_boosting"]),
        "",
        "## Methodology (for viva)",
        "",
        "- Labeled ground truth is stored in `ActivityLog.metadata.ground_truth` via `/api/label-recent-activity`.",
        "- Export uses the local SQLite DB into a CSV with `keyword_score`, `app_switch_rate`, `idle_time_seconds`, and `ground_truth`.",
        "- Split: stratified train/test (25% test).",
        "- Stability is a proxy metric: `100 - avg absolute delta` over consecutive predicted focus scores.",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_JSON}")
    print(f"Wrote {OUT_MD}")


if __name__ == "__main__":
    main()

