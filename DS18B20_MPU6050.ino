#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <OneWire.h>
#include <DallasTemperature.h>

Adafruit_MPU6050 mpu;

// DS18B20 DATA pin connected to ESP32 GPIO 4[span_10](start_span)[span_10](end_span)[span_11](start_span)[span_11](end_span)
#define ONE_WIRE_BUS 4

OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature tempSensor(&oneWire);

void setup() {
  Serial.begin(115200);
  delay(1000);

  // Start I2C on SDA = GPIO 21, SCL = GPIO 22[span_12](start_span)[span_12](end_span)[span_13](start_span)[span_13](end_span)
  Wire.begin(21, 22);

  Serial.println("Initializing sensors...");

  // Start MPU6050 at address 0x68[span_14](start_span)[span_14](end_span)
  if (!mpu.begin(0x68, &Wire)) {
    Serial.println("MPU6050 not found! Check wiring.");
    // while (1) {
    //   delay(10);
    // }
  }
  Serial.println("MPU6050 ready!");

  // Configure MPU6050 ranges (optional, good defaults)
  mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
  mpu.setGyroRange(MPU6050_RANGE_500_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);

  // Start DS18B20 temperature sensor[span_15](start_span)[span_15](end_span)[span_16](start_span)[span_16](end_span)
  tempSensor.begin();
  Serial.println("DS18B20 ready!");
  Serial.println("========================================");
}

void loop() {
  sensors_event_t a, g, mpuTemp;
  mpu.getEvent(&a, &g, &mpuTemp);

  tempSensor.requestTemperatures();
  float temperatureC = tempSensor.getTempCByIndex(0);

  // Print Temperature
  if (temperatureC == DEVICE_DISCONNECTED_C) {
    Serial.println("Temperature: DS18B20 not detected! (Check GPIO 4, 3.3V, GND & 4.7k pull-up)");
  } else {
    Serial.print("Temperature: ");
    Serial.print(temperatureC, 2);
    Serial.println(" C");
  }

  // Print X, Y, Z Acceleration
  Serial.print("Accel X: ");
  Serial.print(a.acceleration.x, 2);
  Serial.print(" m/s^2 | Y: ");
  Serial.print(a.acceleration.y, 2);
  Serial.print(" m/s^2 | Z: ");
  Serial.print(a.acceleration.z, 2);
  Serial.println(" m/s^2");

  Serial.println("----------------------------------------");
  delay(1000);
}