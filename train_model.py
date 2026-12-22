from pathlib import Path
import joblib
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
df = pd.read_csv(BASE_DIR / "motor_features.csv")

drop_cols = {"run_id", "win_idx", "label", "rows_in_win"}
feature_cols = [c for c in df.columns if c not in drop_cols]

X = df[feature_cols].replace([np.inf, -np.inf], np.nan)
X = X.fillna(X.median(numeric_only=True))
y = df["label"].astype(str)
groups = df["run_id"].astype(str)


def group_shuffle_split_indices(groups_series, y_series, test_size=0.2, seed=42):
    rng = np.random.default_rng(seed)
    unique_runs = np.array(sorted(groups_series.unique()))
    run_labels = np.array([y_series[groups_series == r].iloc[0] for r in unique_runs])

    test_runs = set()
    for lbl in np.unique(run_labels):
        lbl_runs = unique_runs[run_labels == lbl]
        n_test = max(1, int(round(len(lbl_runs) * test_size)))
        chosen = rng.choice(lbl_runs, size=min(n_test, len(lbl_runs) - 1), replace=False)
        test_runs.update(chosen.tolist())

    test_mask = groups_series.isin(test_runs).to_numpy()
    train_mask = ~test_mask
    return np.where(train_mask)[0], np.where(test_mask)[0]


def print_metrics(y_true, y_pred, labels):
    cm = np.zeros((len(labels), len(labels)), dtype=int)
    idx_map = {lbl: i for i, lbl in enumerate(labels)}
    for t, p in zip(y_true, y_pred):
        cm[idx_map[t], idx_map[p]] += 1

    print("\nLabels order:", labels)
    print("Confusion Matrix (rows=actual, cols=pred):")
    print(cm)

    acc = np.mean(np.array(y_true) == np.array(y_pred))
    print(f"\nAccuracy: {acc:.3f}")

    print("\nPer-class Precision / Recall / F1:")
    for i, lbl in enumerate(labels):
        tp = cm[i, i]
        fp = cm[:, i].sum() - tp
        fn = cm[i, :].sum() - tp
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        print(f"  {lbl:14s} -> P={prec:.3f}  R={rec:.3f}  F1={f1:.3f}  (support={cm[i, :].sum()})")


train_idx, test_idx = group_shuffle_split_indices(groups, y, test_size=0.2, seed=42)
X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
labels = sorted(y.unique())

print("Train rows:", len(train_idx), "| Test rows:", len(test_idx))
print("Test classes:", y_test.value_counts().to_dict())

used_sklearn = False
try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import classification_report, confusion_matrix

    clf = RandomForestClassifier(
        n_estimators=200,
        random_state=42,
        class_weight="balanced",
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)
    preds = clf.predict(X_test)

    print("\n[RandomForestClassifier]")
    print(labels)
    print(confusion_matrix(y_test, preds, labels=labels))
    print(classification_report(y_test, preds, digits=3))

    importances = pd.Series(clf.feature_importances_, index=feature_cols).sort_values(ascending=False)
    print("\nTop 10 Features:")
    print(importances.head(10))

    joblib.dump(
        {"model_type": "sklearn_rf", "model": clf, "features": feature_cols, "labels": labels},
        BASE_DIR / "motor_rf_model.joblib",
    )
    used_sklearn = True

except Exception as e:
    print(f"\n[Fallback] sklearn load/run blocked ({type(e).__name__}: {e})")
    # Standardize using train stats only (no leakage)
    mean = X_train.mean(axis=0)
    std = X_train.std(axis=0).replace(0, 1.0)
    X_tr_s = ((X_train - mean) / std).to_numpy(dtype=float)
    X_te_s = ((X_test - mean) / std).to_numpy(dtype=float)

    centroids = {}
    for lbl in labels:
        centroids[lbl] = X_tr_s[y_train.to_numpy() == lbl].mean(axis=0)

    preds_list = []
    for row in X_te_s:
        best_lbl = min(labels, key=lambda lbl: np.linalg.norm(row - centroids[lbl]))
        preds_list.append(best_lbl)
    preds = np.array(preds_list)

    print_metrics(y_test.to_numpy(), preds, labels)

    # Feature sensitivity from class-centroid spread
    c_mat = np.vstack([centroids[lbl] for lbl in labels])
    spread = pd.Series(np.std(c_mat, axis=0), index=feature_cols).sort_values(ascending=False)
    print("\nTop 10 Discriminative Features (Centroid Spread):")
    print(spread.head(10))

    joblib.dump(
        {
            "model_type": "numpy_centroid_fallback",
            "mean": mean.to_dict(),
            "std": std.to_dict(),
            "centroids": {k: v.tolist() for k, v in centroids.items()},
            "features": feature_cols,
            "labels": labels,
        },
        BASE_DIR / "motor_rf_model.joblib",
    )

print("\nSaved model to:", BASE_DIR / "motor_rf_model.joblib")
print("Used sklearn RF:", used_sklearn)