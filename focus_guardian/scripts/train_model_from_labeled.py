import argparse
import pickle
from pathlib import Path

import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split


ROOT = Path(__file__).resolve().parent.parent
DATASET_DEFAULT = ROOT / "datasets" / "focus_guardian_labeled.csv"
MODEL_OUT_DEFAULT = ROOT / "ml_models" / "focus_model_real.pkl"
FEATURES = ["keyword_score", "app_switch_rate", "idle_time_seconds"]


def main():
    parser = argparse.ArgumentParser(description="Train a model using labeled Focus Guardian dataset.")
    parser.add_argument("--dataset", default=str(DATASET_DEFAULT), help="CSV path with ground_truth column")
    parser.add_argument("--model-out", default=str(MODEL_OUT_DEFAULT), help="Output pickle path")
    parser.add_argument("--algo", choices=["rf", "gb"], default="rf", help="Algorithm")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    ds_path = Path(args.dataset)
    if not ds_path.exists():
        raise FileNotFoundError(f"Dataset not found: {ds_path}. Export it first.")

    df = pd.read_csv(ds_path)
    df = df[df["ground_truth"].isin([0, 1])].copy()
    if len(df) < 40:
        raise ValueError(f"Not enough labeled rows ({len(df)}). Aim for 100–300 for credible metrics.")

    x = df[FEATURES]
    y = df["ground_truth"].astype(int)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, random_state=args.seed, stratify=y
    )

    if args.algo == "gb":
        model = GradientBoostingClassifier(random_state=args.seed)
        name = "GradientBoosting"
    else:
        model = RandomForestClassifier(n_estimators=180, random_state=args.seed)
        name = "RandomForest"

    model.fit(x_train, y_train)
    preds = model.predict(x_test)
    print(f"Model: {name}")
    print(classification_report(y_test, preds, zero_division=0))

    out_path = Path(args.model_out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as f:
        pickle.dump(model, f)
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
