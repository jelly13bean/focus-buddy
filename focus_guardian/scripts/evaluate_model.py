import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import confusion_matrix, precision_score, recall_score
from sklearn.model_selection import train_test_split


ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "ml_models" / "dummy_focus_dataset.csv"
REPORT_DIR = ROOT / "reports"
REPORT_JSON = REPORT_DIR / "model_evaluation.json"
REPORT_MD = REPORT_DIR / "model_evaluation.md"
FEATURES = ["keyword_score", "app_switch_rate", "idle_time_seconds"]
TARGET = "is_distracted"


def focus_score_stability(distraction_probabilities):
    scores = [round((1.0 - p) * 100.0, 2) for p in distraction_probabilities]
    if len(scores) < 2:
        return 100.0
    deltas = [abs(scores[idx] - scores[idx - 1]) for idx in range(1, len(scores))]
    avg_delta = sum(deltas) / len(deltas)
    return round(max(0.0, 100.0 - avg_delta), 2)


def evaluate_estimator(name, estimator, x_train, x_test, y_train, y_test):
    estimator.fit(x_train, y_train)
    predictions = estimator.predict(x_test)
    probabilities = estimator.predict_proba(x_test)[:, 1]
    tn, fp, fn, tp = confusion_matrix(y_test, predictions, labels=[0, 1]).ravel()
    false_positive_rate = float(fp / (fp + tn)) if (fp + tn) else 0.0
    return {
        "model": name,
        "precision": round(float(precision_score(y_test, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, predictions, zero_division=0)), 4),
        "false_positive_rate": round(false_positive_rate, 4),
        "focus_score_stability": focus_score_stability(probabilities.tolist()),
        "support": int(len(y_test)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def write_markdown_report(results):
    generated_at = datetime.now(timezone.utc).isoformat()
    lines = [
        "# Focus Guardian Model Evaluation",
        "",
        f"- Generated at: `{generated_at}`",
        f"- Dataset: `{DATA_PATH}`",
        f"- Samples: `{results['dataset_rows']}`",
        "",
        "## Metrics",
        "",
        "| Model | Precision | Recall | False Positive Rate | Focus Score Stability | Support |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for model_result in results["models"]:
        lines.append(
            f"| {model_result['model']} | {model_result['precision']:.4f} | "
            f"{model_result['recall']:.4f} | {model_result['false_positive_rate']:.4f} | "
            f"{model_result['focus_score_stability']:.2f} | {model_result['support']} |"
        )
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- `focus_score_stability` is a proxy metric: `100 - avg absolute delta` over consecutive predicted focus scores.",
            "- This baseline uses the project dataset and is intended for reproducible benchmarking in viva/demo.",
        ]
    )
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Evaluate Focus Guardian classifiers on the training dataset.")
    parser.add_argument("--test-size", type=float, default=0.3, help="Test split ratio.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    args = parser.parse_args()

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}. Run scripts/train_model.py first.")

    df = pd.read_csv(DATA_PATH)
    if not all(col in df.columns for col in FEATURES + [TARGET]):
        raise ValueError("Dataset is missing required columns.")

    x = df[FEATURES]
    y = df[TARGET]
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=args.test_size, random_state=args.seed, stratify=y
    )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    model_results = [
        evaluate_estimator("RandomForest", RandomForestClassifier(n_estimators=140, random_state=args.seed), x_train, x_test, y_train, y_test),
        evaluate_estimator("GradientBoosting", GradientBoostingClassifier(random_state=args.seed), x_train, x_test, y_train, y_test),
    ]
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(DATA_PATH),
        "dataset_rows": int(len(df)),
        "features": FEATURES,
        "target": TARGET,
        "seed": args.seed,
        "test_size": args.test_size,
        "models": model_results,
    }
    REPORT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    write_markdown_report(payload)
    print(f"Wrote {REPORT_JSON}")
    print(f"Wrote {REPORT_MD}")


if __name__ == "__main__":
    main()
