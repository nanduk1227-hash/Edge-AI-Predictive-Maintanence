#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_INA219.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <math.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_ADDR 0x3C

#define SDA_PIN 21
#define SCL_PIN 22
#define ONE_WIRE_BUS 4
#define IN1_PIN 26
#define IN2_PIN 27
#define ENA_PIN 25

// ನಿನ್ನ ಬ್ರೆಡ್‌ಬೋರ್ಡ್ ತಂತಿಗಳಿಗೆ ತಕ್ಕಂತೆ GPIO ಸ್ವ್ಯಾಪ್ ಮಾಡಬೇಕಾದರೆ ಇಲ್ಲಿ ಬದಲಿಸು
#define GREEN_LED_PIN 19
#define RED_LED_PIN   23
#define BUZZER_PIN    18
const bool LED_ACTIVE_HIGH = true;

const int PWM_FREQ = 20000;
const int PWM_RES  = 8;

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);
Adafruit_INA219 ina219;
Adafruit_MPU6050 mpu;
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature sensors(&oneWire);

int runId = 1;
String currentLabel = "NORMAL";
String aiStatus = "NORMAL";
int currentPwm = 255;
int motorState = 1;

float lastTempC = 0.0f;
float lastVoltV = 0.0f;
float lastCurrMA = 0.0f;
float lastRpm = 0.0f;
bool oledReady = false;
bool mpuReady = false;

unsigned long startMs = 0;
unsigned long lastPrintMs = 0;
unsigned long lastBeepMs = 0;
bool beepState = false;
String serialCmdLine = "";

void writeLed(int pin, bool on) {
  if (LED_ACTIVE_HIGH) {
    digitalWrite(pin, on ? HIGH : LOW);
  } else {
    digitalWrite(pin, on ? LOW : HIGH);
  }
}

void drawOled() {
  if (!oledReady) return;
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);

  display.print("CONDITION: ");
  display.println(aiStatus);

  display.print("TEMP: ");
  display.print(lastTempC, 1);
  display.println(" C");

  display.print("VOLT: ");
  display.print(lastVoltV, 2);
  display.println(" V");

  display.print("CURR: ");
  display.print(lastCurrMA, 1);
  display.println(" mA");

  display.print("PWM : ");
  display.print(currentPwm);
  display.print("  RPM: ");
  display.println((int)lastRpm);

  display.display();
}

void applyOutputs() {
  if (aiStatus == "OFF" || currentPwm <= 0) {
    motorState = 0;
    digitalWrite(IN1_PIN, LOW);
    digitalWrite(IN2_PIN, LOW);
    ledcWrite(ENA_PIN, 0);

    writeLed(GREEN_LED_PIN, false);
    writeLed(RED_LED_PIN, false);
    digitalWrite(BUZZER_PIN, LOW);
    beepState = false;
  } else if (aiStatus == "ABNORMAL") {
    motorState = 1;
    digitalWrite(IN1_PIN, HIGH);
    digitalWrite(IN2_PIN, LOW);
    ledcWrite(ENA_PIN, currentPwm);

    // ABNORMAL: ಗ್ರೀನ್ OFF, ರೆಡ್ FULL ON, ಬಜರ್ BEEP
    writeLed(GREEN_LED_PIN, false);
    writeLed(RED_LED_PIN, true);

    unsigned long now = millis();
    if (now - lastBeepMs >= 400) {
      lastBeepMs = now;
      beepState = !beepState;
      digitalWrite(BUZZER_PIN, beepState ? HIGH : LOW);
    }
  } else {
    motorState = 1;
    digitalWrite(IN1_PIN, HIGH);
    digitalWrite(IN2_PIN, LOW);
    ledcWrite(ENA_PIN, currentPwm);

    // NORMAL: ಗ್ರೀನ್ ON, ರೆಡ್ OFF, ಬಜರ್ OFF
    writeLed(GREEN_LED_PIN, true);
    writeLed(RED_LED_PIN, false);
    digitalWrite(BUZZER_PIN, LOW);
    beepState = false;
  }
}

void setCondition(char cmd) {
  switch (cmd) {
    case 'N':
      currentLabel = "NORMAL";
      currentPwm = 255;
      aiStatus = "NORMAL";
      break;
    case 'L':
      currentLabel = "LOW_RPM";
      currentPwm = 160;
      break;
    case 'T':
      currentLabel = "TEMP_HIGH_SIM";
      currentPwm = 255;
      break;
    case 'O':
      currentLabel = "MOTOR_OFF";
      currentPwm = 0;
      aiStatus = "OFF";
      break;
    default:
      return;
  }
  runId++;
  startMs = millis();
  applyOutputs();
  drawOled();
}

void handleSerialLine(String line) {
  line.trim();
  if (line.length() == 0) return;

  if (line.startsWith("S:")) {
    String st = line.substring(2);
    st.trim();
    if (st == "NORMAL" || st == "ABNORMAL" || st == "OFF") {
      aiStatus = st;
      applyOutputs();
      drawOled();
    }
    return;
  }

  char c = toupper(line.charAt(0));
  if (c == 'N' || c == 'L' || c == 'T' || c == 'O') {
    setCondition(c);
  }
}

void setup() {
  Serial.begin(115200);
  delay(400);

  pinMode(IN1_PIN, OUTPUT);
  pinMode(IN2_PIN, OUTPUT);
  pinMode(GREEN_LED_PIN, OUTPUT);
  pinMode(RED_LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  ledcAttach(ENA_PIN, PWM_FREQ, PWM_RES);

  Wire.begin(SDA_PIN, SCL_PIN);
  oledReady = display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  if (oledReady) {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 10);
    display.println("ESP32 AI MONITOR");
    display.display();
  }

  ina219.begin();
  mpuReady = mpu.begin();
  if (mpuReady) {
    mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
    mpu.setGyroRange(MPU6050_RANGE_500_DEG);
    mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
  }
  sensors.begin();

  applyOutputs();
  drawOled();
  startMs = millis();
}

void loop() {
  while (Serial.available() > 0) {
    char ch = (char)Serial.read();
    if (ch == '\n') {
      handleSerialLine(serialCmdLine);
      serialCmdLine = "";
    } else if (ch != '\r') {
      serialCmdLine += ch;
    }
  }

  unsigned long now = millis();
  applyOutputs();

  if (now - lastPrintMs < 1000) return;
  lastPrintMs = now;

  sensors.requestTemperatures();
  float tempC = sensors.getTempCByIndex(0);
  if (tempC < -50 || tempC > 125) tempC = 0.0f;

  float ax_g = 0.0f, ay_g = 0.0f, az_g = 1.0f;
  if (mpuReady) {
    sensors_event_t a, g, temp;
    mpu.getEvent(&a, &g, &temp);
    ax_g = a.acceleration.x / 9.80665f;
    ay_g = a.acceleration.y / 9.80665f;
    az_g = a.acceleration.z / 9.80665f;
  }

  float mag = sqrt(ax_g * ax_g + ay_g * ay_g + az_g * az_g);
  float vib_rms_g = fabs(mag - 1.0f);

  float busV = ina219.getBusVoltage_V();
  float shuntV = ina219.getShuntVoltage_mV() / 1000.0f;
  float voltage_V = busV + shuntV;
  float current_mA = ina219.getCurrent_mA();
  float power_mW = ina219.getPower_mW();

  bool powerOff = (voltage_V < 3.0f || currentPwm <= 0);
  int effectiveState = powerOff ? 0 : 1;
  if (powerOff) {
    aiStatus = "OFF";
    currentLabel = "MOTOR_OFF";
  }

  float rpm = (effectiveState == 0) ? 0.0f : (currentPwm * 10.0f);
  unsigned long elapsed = now - startMs;

  lastTempC = tempC;
  lastVoltV = voltage_V;
  lastCurrMA = current_mA;
  lastRpm = rpm;

  applyOutputs();
  drawOled();

  Serial.print(runId); Serial.print(",");
  Serial.print(currentLabel); Serial.print(",");
  Serial.print(elapsed); Serial.print(",");
  Serial.print(tempC, 2); Serial.print(",");
  Serial.print(ax_g, 3); Serial.print(",");
  Serial.print(ay_g, 3); Serial.print(",");
  Serial.print(az_g, 3); Serial.print(",");
  Serial.print(vib_rms_g, 3); Serial.print(",");
  Serial.print(voltage_V, 3); Serial.print(",");
  Serial.print(current_mA, 2); Serial.print(",");
  Serial.print(power_mW, 2); Serial.print(",");
  Serial.print(rpm, 1); Serial.print(",");
  Serial.print(currentPwm); Serial.print(",");
  Serial.println(effectiveState);
}