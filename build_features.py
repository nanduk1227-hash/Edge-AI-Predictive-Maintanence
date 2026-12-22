from pathlib import Path
import numpy as np
import pandas as pd

# ಈ ಸ್ಕ್ರಿಪ್ಟ್ ಇರುವ DC_Motor_Dataset ಫೋಲ್ಡರ್ ಅನ್ನೇ BASE_DIR ಆಗಿ ತೆಗೆದುಕೊಳ್ಳುತ್ತದೆ
BASE_DIR = Path(__file__).resolve().parent

# ನಿಮ್ಮ 4 ಫೋಲ್ಡರ್‌ಗಳ ನಿಖರ ಹೆಸರುಗಳು ಇಲ್ಲಿರಲಿ (ಬದಲಾವಣೆ ಇದ್ದರೆ ಇಲ್ಲಿ ಸರಿಪಡಿಸಿ)
FOLDERS = {
    "Normal": "NORMAL",
    "LOW_RPM": "LOW_RPM",
    "Motor_OFF": "MOTOR_OFF",
    "Temp_High_Simulation": "TEMP_HIGH_SIM",
}

SENSOR_COLS = [
    "temp_C", "ax_g", "ay_g", "az_g", "vibration_rms_g",
    "voltage_V", "current_mA", "power_mW", "pwm"
]


def load_all_runs():
    dfs = []
    missing_folders = []

    for folder_name, expected_label in FOLDERS.items():
        folder = BASE_DIR / folder_name
        if not folder.exists():
            missing_folders.append(folder_name)
            continue

        csv_files = sorted(folder.glob("*.csv"))
        print(f"{folder_name}: {len(csv_files)} CSV files found")

        for csv_path in csv_files:
            df = pd.read_csv(csv_path)

            # STARTUP ಮೆಟಾಡೇಟಾ ಸಾಲುಗಳನ್ನು ತೆಗೆದುಹಾಕುವುದು
            if "label" in df.columns:
                df = df[df["label"].astype(str).str.upper() != "STARTUP"].copy()

            # ಎಲ್ಲಾ ಸಾಲುಗಳಿಗೂ ಸರಿಯಾದ label ಮತ್ತು ಫೈಲ್ ಆಧಾರಿತ run_id ನೀಡುವುದು
            df["label"] = expected_label
            df["run_id"] = f"{expected_label}_{csv_path.stem}"
            dfs.append(df)

    if missing_folders:
        print("Warning - missing folders:", missing_folders)

    if not dfs:
        raise RuntimeError("ಯಾವುದೇ CSV ಫೈಲ್ ಸಿಗಲಿಲ್ಲ. FOLDERS ಹೆಸರುಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.")

    merged = pd.concat(dfs, ignore_index=True)
    merged.to_csv(BASE_DIR / "motor_raw_merged.csv", index=False)
    return merged


def extract_features(raw_df, win_rows=30, step_rows=15):
    feature_rows = []

    for run_id, g in raw_df.groupby("run_id", sort=False):
        g = g.reset_index(drop=True)
        label = g["label"].iloc[0]
        n = len(g)

        # ~30s runs (1 window) vs 120s runs (sliding 30s windows with 50% overlap)
        if n <= win_rows + 2:
            starts = [0]
        else:
            starts = list(range(0, n - win_rows + 1, step_rows))

        for w_idx, start in enumerate(starts):
            seg = g.iloc[start:start + win_rows]
            if len(seg) < 10:
                continue

            feat = {
                "run_id": run_id,
                "win_idx": w_idx,
                "label": label,
                "rows_in_win": len(seg),
            }
            t = np.arange(len(seg), dtype=float)

            for col in SENSOR_COLS:
                if col not in seg.columns:
                    continue
                vals = pd.to_numeric(seg[col], errors="coerce").to_numpy(dtype=float)
                feat[f"{col}_mean"] = np.nanmean(vals)
                feat[f"{col}_std"] = np.nanstd(vals)
                feat[f"{col}_max"] = np.nanmax(vals)
                feat[f"{col}_min"] = np.nanmin(vals)
                if col == "temp_C" and len(vals) > 1:
                    feat["temp_C_slope"] = np.polyfit(t, vals, 1)[0]

            feature_rows.append(feat)

    return pd.DataFrame(feature_rows)


if __name__ == "__main__":
    raw_df = load_all_runs()
    print("Merged raw shape:", raw_df.shape)

    feat_df = extract_features(raw_df, win_rows=30, step_rows=15)
    out_path = BASE_DIR / "motor_features.csv"
    feat_df.to_csv(out_path, index=False)

    print("Saved features to:", out_path)
    print("Features shape:", feat_df.shape)
    print("\nLabel counts:")
    print(feat_df["label"].value_counts())
    print("\nUnique runs per label:")
    print(feat_df.groupby("label")["run_id"].nunique())