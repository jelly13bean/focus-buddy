from pathlib import Path
import pickle
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

ROOT=Path(__file__).resolve().parent.parent
DATA_PATH=ROOT/"ml_models"/"dummy_focus_dataset.csv"
MODEL_PATH=ROOT/"ml_models"/"focus_model.pkl"

def dataset():
    rows=[(0.95,0.05,2,0),(0.85,0.1,4,0),(0.8,0.08,6,0),(0.7,0.18,8,0),(0.4,0.35,25,1),(0.2,0.45,30,1),(0.1,0.55,45,1),(0.3,0.5,35,1),(0.6,0.25,12,0),(0.5,0.32,18,1),(0.9,0.07,3,0),(0.15,0.62,55,1),(0.72,0.2,10,0),(0.25,0.48,28,1)]
    return pd.DataFrame(rows,columns=["keyword_score","app_switch_rate","idle_time_seconds","is_distracted"])

def main():
    df=dataset(); DATA_PATH.parent.mkdir(parents=True,exist_ok=True); df.to_csv(DATA_PATH,index=False)
    X=df[["keyword_score","app_switch_rate","idle_time_seconds"]]; y=df["is_distracted"]
    X_train,X_test,y_train,y_test=train_test_split(X,y,test_size=0.3,random_state=42)
    model=RandomForestClassifier(n_estimators=120,random_state=42); model.fit(X_train,y_train)
    print(classification_report(y_test,model.predict(X_test),zero_division=0))
    with MODEL_PATH.open("wb") as f: pickle.dump(model,f)
    print(f"Model saved: {MODEL_PATH}")
if __name__=="__main__": main()
