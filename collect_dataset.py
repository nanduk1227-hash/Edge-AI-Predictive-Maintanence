import csv
import time
from datetime import datetime
import serial

# Change COM port to match your laptop
PORT = "COM3"
BAUD = 115200

# Arduino still prints 14 fields; we drop 'rpm' (index 11 in values) when saving
HEADERS = [
    "computer_time",
    "run_id",
    "label",
    "elapsed_ms",
    "temp_C",
    "ax_g",
    "ay_g",
    "az_g",
    "vibration_rms_g",
    "voltage_V",
    "current_mA",
    "power_mW",
    "pwm",
    "motor_state"
]

print("Choose condition:")
print("N = Normal")
print("L = Low RPM")
print("O = Motor OFF / IDLE")
print("T = Temperature simulation")

command = input("Enter command (N/L/O/T): ").strip().upper()

if command not in ["N", "L", "O", "T"]:
    raise ValueError("Invalid command")

duration = int(input("Enter duration in seconds (example 120): "))
filename = input("Enter CSV filename (example normal_run_01.csv): ").strip()
if not filename:
    filename = f"{command.lower()}_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

ser = serial.Serial(PORT, BAUD, timeout=2)

# ESP32 may restart when serial port opens
time.sleep(3)
ser.reset_input_buffer()

# Start selected condition
ser.write(command.encode("utf-8"))
ser.flush()

print("Collecting data... Keep the setup safe.")

saved = 0
start = time.time()

with open(filename, "w", newline="", encoding="utf-8") as file:

    writer = csv.writer(file)
    writer.writerow(HEADERS)

    while time.time() - start < duration:

        line = ser.readline().decode(
            "utf-8", errors="ignore"
        ).strip()

        if not line:
            continue

        if line.startswith("run_id,"):
            continue

        values = [v.strip() for v in line.split(",")]

        # ESP32 still sends 14 fields:
        # [0]run_id, [1]label, [2]elapsed_ms, [3]temp_C, [4]ax_g, [5]ay_g, [6]az_g,
        # [7]vibration_rms_g, [8]voltage_V, [9]current_mA, [10]power_mW, [11]rpm, [12]pwm, [13]motor_state
        if len(values) != 14:
            continue

        try:
            values_without_rpm = values[:11] + values[12:]
            row = [datetime.now().isoformat()] + values_without_rpm
            writer.writerow(row)
            saved += 1

            if saved % 10 == 0:
                file.flush()
                print("Rows saved:", saved)

        except Exception:
            continue

# Always stop motor after a collection session
ser.write(b"O")
ser.flush()
time.sleep(1)
ser.close()

print("Collection completed.")
print("Saved rows:", saved)
print("File:", filename)