// #include <OneWire.h>
// #include <DallasTemperature.h>

// // DS18B20 DATA pin
// #define ONE_WIRE_BUS 4

// // Create sensor objects
// OneWire oneWire(ONE_WIRE_BUS);
// DallasTemperature sensors(&oneWire);

// void setup()
// {
//   // Start serial communication
//   Serial.begin(115200);

//   // Start temperature sensor
//   sensors.begin();

//   Serial.println("DS18B20 Temperature Sensor Test");
//   Serial.println("ESP32 Communication Started");
//   Serial.println("--------------------------------");
// }

// void loop()
// {
//   // Request temperature reading
//   sensors.requestTemperatures();

//   // Read temperature in Celsius
//   float temperature = sensors.getTempCByIndex(0);

//   // Check sensor connection
//   if (temperature == DEVICE_DISCONNECTED_C)
//   {
//     Serial.println("Temperature sensor not detected!");
//   }
//   else
//   {
//     Serial.print("Temperature: ");
//     Serial.print(temperature);
//     Serial.println(" °C");
//   }

//   delay(1000);
// }