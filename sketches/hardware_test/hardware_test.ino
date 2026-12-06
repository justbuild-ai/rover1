// Hardware test for the ELEGOO Smart Robot Car Kit 3.0 Plus.
// Safe: does NOT spin the wheels. Sweeps the ultrasonic servo and prints
// distance + line sensor readings to the Serial Monitor (9600 baud).
#include <Servo.h>

// ELEGOO 3.0 Plus pin map
const int SERVO_PIN = 3;
const int TRIG_PIN = A5, ECHO_PIN = A4;
const int LINE_L = 2, LINE_M = 4, LINE_R = 10;
const int ENA = 5, ENB = 6;  // motor enable pins, held LOW so motors stay off

Servo neck;

long distanceCm() {
  digitalWrite(TRIG_PIN, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  long us = pulseIn(ECHO_PIN, HIGH, 30000);  // time out after ~5 m
  return us == 0 ? -1 : us / 58;
}

void setup() {
  pinMode(ENA, OUTPUT); pinMode(ENB, OUTPUT);
  digitalWrite(ENA, LOW); digitalWrite(ENB, LOW);
  pinMode(TRIG_PIN, OUTPUT); pinMode(ECHO_PIN, INPUT);
  pinMode(LINE_L, INPUT); pinMode(LINE_M, INPUT); pinMode(LINE_R, INPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(9600);
  neck.attach(SERVO_PIN);
  Serial.println("Hardware test started");
}

void lookAndReport(int angle) {
  neck.write(angle);
  delay(400);
  Serial.print("angle="); Serial.print(angle);
  Serial.print(" distance_cm="); Serial.print(distanceCm());
  Serial.print(" line(L,M,R)=");
  Serial.print(digitalRead(LINE_L)); Serial.print(",");
  Serial.print(digitalRead(LINE_M)); Serial.print(",");
  Serial.println(digitalRead(LINE_R));
}

void loop() {
  digitalWrite(LED_BUILTIN, HIGH);
  lookAndReport(30);   // right
  lookAndReport(90);   // straight
  lookAndReport(150);  // left
  lookAndReport(90);
  digitalWrite(LED_BUILTIN, LOW);
  delay(500);
}
