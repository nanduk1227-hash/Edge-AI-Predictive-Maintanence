import json
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "motor_features.csv"
OUT_JSON = BASE_DIR / "motor_model.json"

df = pd.read_csv(CSV_PATH)
drop_cols = {"run_id", "win_idx", "label", "rows_in_win"}
feature_cols = [c for c in df.columns if c not in drop_cols]

X = df[feature_cols].replace([np.inf, -np.inf], np.nan)
X = X.fillna(X.median(numeric_only=True))
y = df["label"].astype(str)
labels = sorted(y.unique())

mean = X.mean(axis=0).to_dict()
std = X.std(axis=0).replace(0, 1.0).to_dict()
X_s = (X - X.mean(axis=0)) / X.std(axis=0).replace(0, 1.0)

centroids = {}
for lbl in labels:
    centroids[lbl] = X_s.to_numpy()[y.to_numpy() == lbl].mean(axis=0).tolist()

payload = {
    "model_type": "json_centroid",
    "features": feature_cols,
    "labels": labels,
    "mean": mean,
    "std": std,
    "centroids": centroids,
}
OUT_JSON.write_text(json.dumps(payload), encoding="utf-8")
print("Saved:", OUT_JSON)