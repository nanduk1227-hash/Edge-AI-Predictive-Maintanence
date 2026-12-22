// L298N Pins
const int ENA = 25;
const int IN1 = 26;
const int IN2 = 27;

// A3144 Hall Sensor Pin
const int HALL_PIN = 33;

volatile unsigned long pulseCount = 0;
volatile unsigned long lastPulseMicros = 0;
const unsigned long debounceMicros = 80000; // 80 ms debounce

unsigned long lastRpmTime = 0;
const unsigned long rpmIntervalMs = 1000;

unsigned long lastSpeedTime = 0;
const unsigned long speedIntervalMs = 5000; // ಪ್ರತಿ 5 ಸೆಕೆಂಡಿಗೆ ಸ್ಪೀಡ್ ಬದಲಾವಣೆ

const int speeds[] = {100, 150, 200, 255, 0};
const int numSpeeds = sizeof(speeds) / sizeof(speeds[0]);
int speedIndex = 0;

// Moving average buffer
const int AVG_WINDOW = 4;
float rpmHistory[AVG_WINDOW] = {0};
int historyIndex = 0;
int historyCount = 0;

void IRAM_ATTR onHallPulse() {
  unsigned long nowMicros = micros();
  if (nowMicros - lastPulseMicros >= debounceMicros) {
    pulseCount++;
    lastPulseMicros = nowMicros;
  }
}

void applyMotorSpeed(int pwmVal) {
  digitalWrite(IN1, HIGH);
  digitalWrite(IN2, LOW);
  analogWrite(ENA, pwmVal);

  Serial.print("--- PWM Speed set to: ");
  Serial.print(pwmVal);
  Serial.println(" ---");
}

void setup() {
  Serial.begin(115200);

  pinMode(ENA, OUTPUT);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);

  pinMode(HALL_PIN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(HALL_PIN), onHallPulse, FALLING);

  unsigned long startMillis = millis();
  lastRpmTime = startMillis;
  lastSpeedTime = startMillis;

  applyMotorSpeed(speeds[speedIndex]);
}

void loop() {
  unsigned long now = millis();

  // ಪ್ರತಿ 5 ಸೆಕೆಂಡಿಗೆ ಮುಂದಿನ PWM ಸ್ಪೀಡ್‌ಗೆ ಬದಲಾಯಿಸಲು
  if (now - lastSpeedTime >= speedIntervalMs) {
    speedIndex = (speedIndex + 1) % numSpeeds;
    applyMotorSpeed(speeds[speedIndex]);
    lastSpeedTime = now;
  }

  // ಪ್ರತಿ 1 ಸೆಕೆಂಡಿಗೆ RPM ಲೆಕ್ಕಾಚಾರ
  if (now - lastRpmTime >= rpmIntervalMs) {
    noInterrupts();
    unsigned long count = pulseCount;
    pulseCount = 0;
    interrupts();

    float rawRpm = (count * 60.0) / (rpmIntervalMs / 1000.0);

    rpmHistory[historyIndex] = rawRpm;
    historyIndex = (historyIndex + 1) % AVG_WINDOW;
    if (historyCount < AVG_WINDOW) {
      historyCount++;
    }

    float sum = 0;
    for (int i = 0; i < historyCount; i++) {
      sum += rpmHistory[i];
    }
    float avgRpm = sum / historyCount;

    Serial.print("PWM: ");
    Serial.print(speeds[speedIndex]);
    Serial.print(" | Pulses/sec: ");
    Serial.print(count);
    Serial.print(" | RPM: ");
    Serial.print(rawRpm, 1);
    Serial.print(" | Avg RPM: ");
    Serial.println(avgRpm, 1);

    lastRpmTime = now;
  }
}