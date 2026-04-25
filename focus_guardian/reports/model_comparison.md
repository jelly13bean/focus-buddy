# Focus Guardian — Model Comparison

Dataset: `focus_guardian_labeled.csv` · 320 samples · 25% test split · 5-fold CV

| Model | Accuracy | Precision | Recall | F1 | AUC-ROC | CV Accuracy ± std |
|---|---|---|---|---|---|---|
| **Random Forest ⭐** | 0.9125 | 0.8148 | 0.9167 | 0.8627 | 0.9643 | 0.934 ± 0.023 |
| **Gradient Boosting** | 0.8875 | 0.7778 | 0.8750 | 0.8235 | 0.9621 | 0.919 ± 0.021 |
| **Logistic Regression** | 0.9125 | 0.8696 | 0.8333 | 0.8511 | 0.9688 | 0.916 ± 0.032 |

## Charts

![Model Comparison](model_comparison.png)
![Confusion Matrix](confusion_matrix.png)
![SHAP Feature Importance](shap_summary.png)