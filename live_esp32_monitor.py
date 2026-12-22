import json
import time
from collections import deque
from pathlib import Path
import numpy as np
import serial

try:
    import msvcrt
except ImportError:
    msvcrt = None

PORT = "COM3"
BAUD = 115200
BASE_DIR = Path(__file__).resolve().parent
MODEL_JSON = BASE_DIR / "motor_model.json"

SENSOR_COLS = [
    "temp_C", "ax_g", "ay_g", "az_g", "vibration_rms_g",
    "voltage_V", "current_mA", "power_mW", "pwm"
]
WIN_ROWS = 30
MIN_ROWS = 1


def load_json_model(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    features = data["features"]
    labels = data["labels"]
    mean = np.array([data["mean"].get(k, 0.0) for k in features], dtype=float)
    std = np.array([data["std"].get(k, 1.0) or 1.0 for k in features], dtype=float)
    centroids = {
        lbl: np.array(data["centroids"][lbl], dtype=float)
        for lbl in labels if lbl in data.get("centroids", {})
    }
    return features, mean, std, centroids


def compute_window_features(buf, feature_names):
    feat = {}
    n = len(buf)
    t = np.arange(n, dtype=float)
    for col in SENSOR_COLS:
        vals = np.array([row[col] for row in buf], dtype=float)
        feat[f"{col}_mean"] = float(np.nanmean(vals))
        feat[f"{col}_std"] = float(np.nanstd(vals)) if n > 1 else 0.0
        feat[f"{col}_max"] = float(np.nanmax(vals))
        feat[f"{col}_min"] = float(np.nanmin(vals))
        if col == "temp_C":
            feat["temp_C_slope"] = float(np.polyfit(t, vals, 1)[0]) if n > 1 else 0.0
    return np.array([feat.get(k, 0.0) for k in feature_names], dtype=float)


def predict_ai_class(x_vec, features, mean, std, centroids):
    x_norm = (x_vec - mean) / std
    dists = {lbl: float(np.linalg.norm(x_norm - centroids[lbl])) for lbl in centroids}
    best_lbl = min(dists, key=dists.get)
    return best_lbl, dists


def send_status(ser, status: str, last_sent: str, last_send_ts: float):
    now = time.monotonic()
    if status != last_sent or (now - last_send_ts) >= 2.0:
        ser.write(f"S:{status}\n".encode("utf-8"))
        ser.flush()
        return status, now
    return last_sent, last_send_ts


def main():
    if not MODEL_JSON.exists():
        raise FileNotFoundError(f"Model JSON not found: {MODEL_JSON}")

    features, mean, std, centroids = load_json_model(MODEL_JSON)
    buf = deque(maxlen=WIN_ROWS)
    last_sent_status = ""
    last_send_ts = 0.0

    ser = serial.Serial(PORT, BAUD, timeout=2)
    time.sleep(2)
    ser.reset_input_buffer()

    print("Live AI Monitor (Pure AI) started. Keys: N (PWM 230), L (PWM 135), T (Temp sim), O (OFF), Q (Quit)")
    try:
        while True:
            if msvcrt is not None and msvcrt.kbhit():
                ch = msvcrt.getwch().upper()
                if ch == "Q":
                    break
                if ch in ("N", "L", "T", "O"):
                    ser.write(f"{ch}\n".encode("utf-8"))
                    ser.flush()
                    buf.clear()
                    last_sent_status = ""
                    print(f"[CMD SENT] {ch} (buffer cleared -> pure AI)")

            raw = ser.readline().decode("utf-8", errors="ignore").strip()
            if not raw:
                continue
            parts = [p.strip() for p in raw.split(",")]
            if len(parts) != 14:
                continue

            try:
                temp_c = float(parts[3])
                ax_g = float(parts[4])
                ay_g = float(parts[5])
                az_g = float(parts[6])
                vib = float(parts[7])
                volt = float(parts[8])
                curr = float(parts[9])
                pwr = float(parts[10])
                pwm = float(parts[12])
                motor_state = int(float(parts[13]))
            except ValueError:
                continue

            if motor_state == 0 or pwm <= 0 or volt < 3.0:
                last_sent_status, last_send_ts = send_status(ser, "OFF", last_sent_status, last_send_ts)
                print(f"[OFF] T={temp_c:.2f}C V={volt:.2f}V I={curr:.1f}mA PWM={pwm:.0f}")
                buf.clear()
                continue

            buf.append({
                "temp_C": temp_c, "ax_g": ax_g, "ay_g": ay_g, "az_g": az_g,
                "vibration_rms_g": vib, "voltage_V": volt, "current_mA": curr,
                "power_mW": pwr, "pwm": pwm
            })

            if len(buf) < MIN_ROWS:
                continue

            x_vec = compute_window_features(buf, features)
            ai_class, dists = predict_ai_class(x_vec, features, mean, std, centroids)

            status = "NORMAL" if ai_class == "NORMAL" else "ABNORMAL"
            last_sent_status, last_send_ts = send_status(ser, status, last_sent_status, last_send_ts)

            d_txt = ", ".join(f"{k}:{v:.2f}" for k, v in sorted(dists.items()))
            print(
                f"[{status}] AI={ai_class} | T={temp_c:.2f}C V={volt:.2f}V "
                f"I={curr:.1f}mA PWM={pwm:.0f} | ({d_txt})"
            )
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        try:
            ser.write(b"S:OFF\n")
            ser.flush()
        except Exception:
            pass
        ser.close()


if __name__ == "__main__":
    main()