#!/usr/bin/env python3
"""
generate_ml_report.py
Produces four artefacts in reports/:
  1. confusion_matrix.png   — visual confusion matrix
  2. shap_summary.png       — SHAP beeswarm feature importance
  3. model_comparison.png   — bar chart of RF vs GBM vs LR accuracy
  4. model_comparison.md    — Markdown table of all model metrics

Run from the project root with the venv active:
    python scripts/generate_ml_report.py
"""

import os, sys, warnings
import pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")          # headless – no display needed
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path

from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.metrics import (
    classification_report, confusion_matrix, accuracy_score,
    precision_score, recall_score, f1_score, roc_auc_score
)

warnings.filterwarnings("ignore")

# ── Paths ─────────────────────────────────────────────────
ROOT     = Path(__file__).resolve().parent.parent
DATA_CSV = ROOT / "datasets" / "focus_guardian_labeled.csv"
MODEL_PKL= ROOT / "ml_models"  / "focus_model.pkl"
OUT_DIR  = ROOT / "reports"
OUT_DIR.mkdir(exist_ok=True)

FEATURES = ["keyword_score", "app_switch_rate", "idle_time_seconds"]
TARGET   = "ground_truth"
FEAT_LABELS = ["Keyword Score", "App Switch Rate", "Idle Time (s)"]

# ── Palette ───────────────────────────────────────────────
CLR_PRIMARY  = "#5a4e9b"
CLR_ACCENT   = "#8f7adf"
CLR_GOOD     = "#7ec98f"
CLR_BAD      = "#e07a7a"
CLR_WARN     = "#f0c96e"
CLR_BG       = "#f8f7fc"

plt.rcParams.update({
    "font.family"   : "DejaVu Sans",
    "axes.spines.top"   : False,
    "axes.spines.right" : False,
    "axes.facecolor"    : CLR_BG,
    "figure.facecolor"  : "white",
})

# ── Load data ─────────────────────────────────────────────
print("Loading dataset …")
df = pd.read_csv(DATA_CSV)
X  = df[FEATURES].values
y  = df[TARGET].values

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, stratify=y, random_state=42
)

# ── Models ────────────────────────────────────────────────
models = {
    "Random\nForest":          RandomForestClassifier(n_estimators=180, random_state=42),
    "Gradient\nBoosting":      GradientBoostingClassifier(n_estimators=120, learning_rate=0.08, random_state=42),
    "Logistic\nRegression":    LogisticRegression(max_iter=500, random_state=42),
}

# ── 1. Confusion Matrix ────────────────────────────────────
print("Generating confusion matrix …")
with open(MODEL_PKL, "rb") as f:
    rf_model = pickle.load(f)

y_pred = rf_model.predict(X_test)
cm     = confusion_matrix(y_test, y_pred)

fig, ax = plt.subplots(figsize=(5.5, 4.5))
im = ax.imshow(cm, cmap="Purples")

# Annotate cells
for i in range(2):
    for j in range(2):
        color = "white" if cm[i,j] > cm.max() / 2 else CLR_PRIMARY
        ax.text(j, i, str(cm[i,j]), ha="center", va="center",
                fontsize=22, fontweight="bold", color=color)

ax.set_xticks([0,1]); ax.set_yticks([0,1])
ax.set_xticklabels(["Predicted\nFocused", "Predicted\nDistracted"], fontsize=10)
ax.set_yticklabels(["Actual\nFocused", "Actual\nDistracted"], fontsize=10)
ax.set_title("Confusion Matrix — Random Forest", fontsize=13, fontweight="bold",
             color=CLR_PRIMARY, pad=14)
fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
plt.tight_layout()
out = OUT_DIR / "confusion_matrix.png"
plt.savefig(out, dpi=150, bbox_inches="tight")
plt.close()
print(f"  ✓  {out}")

# ── 2. SHAP Summary Plot ───────────────────────────────────
print("Generating SHAP summary …")
try:
    import shap
    explainer  = shap.TreeExplainer(rf_model)
    shap_vals  = explainer.shap_values(X_test)

    # For binary RF shap_values returns list [class0, class1]
    sv = shap_vals[1] if isinstance(shap_vals, list) else shap_vals

    fig, ax = plt.subplots(figsize=(7, 4))
    # Manual dot beeswarm (avoids shap's pyplot show() call)
    means = np.abs(sv).mean(axis=0)
    order = np.argsort(means)
    colors = [CLR_GOOD, CLR_WARN, CLR_ACCENT]

    bars = ax.barh(
        [FEAT_LABELS[i] for i in order],
        means[order],
        color=[colors[i] for i in order],
        edgecolor="white", linewidth=0.8
    )
    for bar, val in zip(bars, means[order]):
        ax.text(val + 0.002, bar.get_y() + bar.get_height()/2,
                f"{val:.3f}", va="center", fontsize=10, color=CLR_PRIMARY)

    ax.set_xlabel("Mean |SHAP value| → impact on distraction probability", fontsize=10)
    ax.set_title("SHAP Feature Importance — Focus Guardian RF Model",
                 fontsize=12, fontweight="bold", color=CLR_PRIMARY)
    ax.set_facecolor(CLR_BG)
    plt.tight_layout()
    out = OUT_DIR / "shap_summary.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✓  {out}")
except Exception as e:
    print(f"  ⚠  SHAP skipped: {e}")

# ── 3 & 4. Model Comparison ───────────────────────────────
print("Running model comparison …")
results = {}
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

for name, clf in models.items():
    clf.fit(X_train, y_train)
    yp    = clf.predict(X_test)
    acc   = accuracy_score(y_test, yp)
    prec  = precision_score(y_test, yp, zero_division=0)
    rec   = recall_score(y_test, yp, zero_division=0)
    f1    = f1_score(y_test, yp, zero_division=0)
    try:
        auc = roc_auc_score(y_test, clf.predict_proba(X_test)[:,1])
    except Exception:
        auc = float("nan")
    cv_scores = cross_val_score(clf, X, y, cv=cv, scoring="accuracy")
    results[name] = dict(acc=acc, prec=prec, rec=rec, f1=f1, auc=auc,
                         cv_mean=cv_scores.mean(), cv_std=cv_scores.std())
    print(f"    {name.replace(chr(10),' '):<22}  acc={acc:.4f}  f1={f1:.4f}")

# Bar chart
fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
names     = list(results.keys())
bar_colors= [CLR_ACCENT, CLR_WARN, CLR_GOOD]

for ax, metric, label in [
    (axes[0], "acc", "Accuracy"),
    (axes[1], "f1",  "F1 Score (Distracted class)")
]:
    vals = [results[n][metric] for n in names]
    bars = ax.bar(names, vals, color=bar_colors, width=0.5,
                  edgecolor="white", linewidth=0.8)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel(label, fontsize=10, color=CLR_PRIMARY)
    ax.set_title(label, fontsize=11, fontweight="bold", color=CLR_PRIMARY)
    for bar, val in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width()/2, val + 0.015,
                f"{val:.3f}", ha="center", va="bottom", fontsize=9,
                fontweight="bold", color=CLR_PRIMARY)
    ax.set_facecolor(CLR_BG)
    ax.set_xticklabels(names, fontsize=9)

axes[0].axhline(0.91, color=CLR_PRIMARY, linestyle="--", linewidth=0.8, alpha=0.5)
fig.suptitle("Model Comparison — Random Forest vs Gradient Boosting vs Logistic Regression",
             fontsize=11, fontweight="bold", color=CLR_PRIMARY, y=1.02)
plt.tight_layout()
out = OUT_DIR / "model_comparison.png"
plt.savefig(out, dpi=150, bbox_inches="tight")
plt.close()
print(f"  ✓  {out}")

# Markdown table
md_lines = [
    "# Focus Guardian — Model Comparison\n",
    f"Dataset: `{DATA_CSV.name}` · {len(df)} samples · 25% test split · 5-fold CV\n",
    "| Model | Accuracy | Precision | Recall | F1 | AUC-ROC | CV Accuracy ± std |",
    "|---|---|---|---|---|---|---|",
]
highlight = {"Random\nForest"}
for name, r in results.items():
    tag = " ⭐" if name in highlight else ""
    md_lines.append(
        f"| **{name.replace(chr(10),' ')}{tag}** "
        f"| {r['acc']:.4f} | {r['prec']:.4f} | {r['rec']:.4f} "
        f"| {r['f1']:.4f} | {r['auc']:.4f} | {r['cv_mean']:.3f} ± {r['cv_std']:.3f} |"
    )
md_lines += [
    "",
    "## Charts",
    "",
    "![Model Comparison](model_comparison.png)",
    "![Confusion Matrix](confusion_matrix.png)",
    "![SHAP Feature Importance](shap_summary.png)",
]
out = OUT_DIR / "model_comparison.md"
out.write_text("\n".join(md_lines))
print(f"  ✓  {out}")

print("\n✅ All reports written to", OUT_DIR)
