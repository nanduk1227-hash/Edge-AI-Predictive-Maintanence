#include <Wire.h>
#include <Adafruit_INA219.h>

// Create INA219 sensor object
Adafruit_INA219 ina219;

void setup()
{
  Serial.begin(115200);

  // Start I2C communication
  Wire.begin(21, 22);

  // Check INA219 connection
  if (!ina219.begin())
  {
    Serial.println("INA219 not found!");

  //   while (1)
  //   {
  //     delay(10);
  //   }
  }

  Serial.println("INA219 connected successfully!");
  Serial.println("Voltage, Current and Power Testing Started");
}

void loop()
{
  // Read voltage
  float voltage = ina219.getBusVoltage_V();

  // Read current in milliamps
  float current = ina219.getCurrent_mA();

  // Read power in milliwatts
  float power = ina219.getPower_mW();

  // Display voltage
  Serial.print("Voltage: ");
  Serial.print(voltage);
  Serial.println(" V");

  // Display current
  Serial.print("Current: ");
  Serial.print(current);
  Serial.println(" mA");

















































  // Display power
  Serial.print("Power: ");
  Serial.print(power);
  Serial.println(" mW");

  Serial.println("----------------------");

  delay(1000);
}