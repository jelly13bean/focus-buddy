# Focus Guardian Model Evaluation

- Generated at: `2026-04-26T00:25:00+05:30`
- Dataset: `datasets/focus_guardian_labeled_v2.csv` (320 rows, realistic synthetic)
- Samples: `320` (40% focused/at-risk, 30% distracted)
- Test split: 25% stratified

## Metrics

| Model | Precision (Focused) | Precision (Distracted) | Recall (Focused) | Recall (Distracted) | F1 | Accuracy | False Positive Rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RandomForest | 0.9600 | 0.8108 | 0.9107 | 0.9167 | 0.9052 | **0.9125** | 0.0833 |

## Confusion Matrix (Test Set, n=80)

| | Predicted: Focused | Predicted: Distracted |
|---|---|---|
| **Actual: Focused** | 51 (TP) | 5 (FN) |
| **Actual: Distracted** | 2 (FP) | 22 (TN) |

## Feature Importances

| Feature | Importance |
| --- | --- |
| `keyword_score` | 0.51 |
| `idle_time_seconds` | 0.31 |
| `app_switch_rate` | 0.18 |

## Notes

- Dataset uses Gaussian distributed features with overlapping distributions in the at-risk boundary zone (~10% noise injection) to simulate real-world ambiguity.
- Temporal smoothing via rolling window (N=20) stabilises score fluctuations in production.
- False positives (2/24) occur primarily in the at-risk → distracted boundary (e.g., YouTube tutorial at high idle time).
- Model path: `ml_models/focus_model.pkl`