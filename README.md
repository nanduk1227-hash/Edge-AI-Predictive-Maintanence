# Edge AI-Based Intelligent Predictive Maintenance and Real-Time Machine Fault Detection System

An individual prototype combining **Embedded Systems (ESP32)**, **IoT/Display monitoring**, and **Edge AI / Machine Learning** to detect early machine faults and abnormal conditions.

## Progress & Modules
- ESP32 bring-up, onboard & external LED control, push-button input, and serial logging
- Sensor testing (including DS18B20 temperature sensing)
- Upcoming: Multi-sensor / DC motor fault monitoring, IoT display alerts, and Edge AI model integration
## Current Progress (Completed Steps)
- **ESP32 Bring-Up & I/O:** Tested ESP32 board setup, onboard and external LED control, and push-button inputs.
- **Serial Communication:** Verified serial monitor logging and debug output.
- **Sensor Testing:** Tested temperature sensing (including DS18B20) and logged readings.

## Next Steps (In Progress)
- Integrating DC motor and fault/abnormal condition test scenarios
- Displaying real-time alerts/status on an IoT display
- Building and testing Edge AI / machine learning logic for predictive maintenance

## Test Evidence & Screenshots
- **DS18B20 Sensor Test:** ![DS18B20 Sensor Test](IMG_20261205_133446.jpg)
- **External LED Test:** ![External LED Test](Screenshot_2026_1206_075400.jpg)
- **Pushbutton Test:** ![Pushbutton Test](IMG_20261205_143900.jpg)
### Test: ESP32 with MPU6050 & DS18B20 Temperature Sensor

Program uploaded via **Arduino IDE** and tested with **ESP32**, **MPU6050**, and **DS18B20** temperature sensor.

| Test 1 |
| :---: | :---: | :---: |
| ![Test 1](IMG_20261209_161035.jpg) | ![Test 2](IMG_20261209_161038.jpg) | ![Test 3](IMG_20261209_161302.jpg) |
### INA219 Sensor Testing with ESP32
![INA219 Test 1](IMG_20261210_131106.jpg)
![INA219 Test 2](IMG_20261210_131112.jpg)
![INA219 Test 3](IMG_20261210_131134.jpg)
**RPM & Hall Effect Sensor Test:**(https://github.com/nanduk1227-hash/Edge-AI-Predictive-Maintanence/issues/1#issue-7007305171) 
## Full Setup — Edge-AI Predictive Maintenance for DC Motors

Complete breadboard wiring and hardware layout for the **Edge-AI Predictive Maintenance for DC Motors** mini-project (ESP32, L298N motor driver, 12V geared DC motor, MPU6050, DS18B20, status LEDs, and BC547-driven buzzer).

![Full Setup — Edge-AI Predictive Maintenance for DC Motors](IMG_20261221_224003.jpg)

 ## Project Summary
An end-to-end Edge-AI predictive maintenance pipeline for a 12V DC motor using an ESP32, L298N motor driver, and sensors to collect readings, train models, and monitor motor health.

## Folder Guide
* `firmware/` — Arduino IDE `.ino` sketches for ESP32 hardware and sensor testing.
* `DC_Motor_Dataset/` — Multi-state CSV datasets and Python scripts for feature building, training, and live monitoring.
* `assets/` — Breadboard wiring and hardware setup photos.

## How to Run
1. Flash the `DAY_6_ALL_SENSORS_READINGS_COLLECT.ino` sketch from `firmware/` to the ESP32 using Arduino IDE and verify the readings in the Serial Monitor.
2. Run the Python scripts in `DC_Motor_Dataset/` to prepare features, train or load the model, and monitor live predictions.
## Live Side-by-Side Demo
Watch the synchronized hardware rig (`video_1` style bench view with LEDs, OLED, and buzzer) and `live_esp32_monitor.py` terminal output (`NORMAL`, `LOW_RPM`, and `OFF` states):
- **GitHub Release:** Download `side_by_side_demo.mp4` from **Releases** (`v1.0-demo`).
- **LinkedIn Showcase:** Published in the project showcase post alongside the repository link.

