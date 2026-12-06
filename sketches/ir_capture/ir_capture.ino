// Prints the code of each IR remote button pressed. Motors held off.
#include <IRremote.hpp>
const int IR_PIN = 12;
void setup() {
  pinMode(5, OUTPUT); pinMode(6, OUTPUT); digitalWrite(5, LOW); digitalWrite(6, LOW);
  Serial.begin(9600);
  IrReceiver.begin(IR_PIN, DISABLE_LED_FEEDBACK);
  Serial.println("IR capture ready");
}
void loop() {
  if (IrReceiver.decode()) {
    IRData &d = IrReceiver.decodedIRData;
    if (!(d.flags & IRDATA_FLAGS_IS_REPEAT)) {
      Serial.print("KEY protocol="); Serial.print(getProtocolString(d.protocol));
      Serial.print(" address=0x"); Serial.print(d.address, HEX);
      Serial.print(" command=0x"); Serial.print(d.command, HEX);
      Serial.print(" raw=0x"); Serial.print((unsigned long)d.decodedRawData, HEX);
      Serial.print(" bits="); Serial.println(d.numberOfBits);
    }
    IrReceiver.resume();
  }
}
