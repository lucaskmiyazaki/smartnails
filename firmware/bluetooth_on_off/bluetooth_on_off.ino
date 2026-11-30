
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>

const int PUMP_PIN = D0;

#define SERVICE_UUID "12345678-1234-1234-1234-123456789abc"
#define CHAR_UUID    "12345678-1234-1234-1234-123456789abd"

void controlPump(String cmd) {
  cmd.trim();
  cmd.toUpperCase();

  if (cmd == "1" || cmd == "ON") {
    digitalWrite(PUMP_PIN, HIGH);
    Serial.println("Pump ON");
  }
  else if (cmd == "0" || cmd == "OFF") {
    digitalWrite(PUMP_PIN, LOW);
    Serial.println("Pump OFF");
  }
}

class PumpCallbacks : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *characteristic) override {
    String cmd = characteristic->getValue().c_str();
    controlPump(cmd);
  }
};

class ServerCallbacks : public BLEServerCallbacks {
  void onDisconnect(BLEServer *server) override {
    digitalWrite(PUMP_PIN, LOW);
    BLEDevice::startAdvertising();
    Serial.println("Disconnected - Pump OFF");
  }
};

void setup() {
  pinMode(PUMP_PIN, OUTPUT);
  digitalWrite(PUMP_PIN, LOW);

  Serial.begin(115200);

  BLEDevice::init("Smart Nail");

  BLEServer *server = BLEDevice::createServer();
  server->setCallbacks(new ServerCallbacks());

  BLEService *service =
    server->createService(SERVICE_UUID);

  BLECharacteristic *characteristic =
    service->createCharacteristic(
      CHAR_UUID,
      BLECharacteristic::PROPERTY_WRITE
    );

  characteristic->setCallbacks(new PumpCallbacks());

  service->start();

  BLEAdvertising *advertising =
    BLEDevice::getAdvertising();

  advertising->addServiceUUID(SERVICE_UUID);
  advertising->start();

  Serial.println("Smart Nail BLE ready");
}

void loop() {
  if (Serial.available()) {
    controlPump(Serial.readStringUntil('\n'));
  }

  delay(10);
}
