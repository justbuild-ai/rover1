// Room explorer: drives around on its own, looks around before turning,
// picks the most open direction, and backs out of dead ends.
// Waits 5 seconds after power-on so you can put it on the floor.
#include <Servo.h>

// ---- Pins (ELEGOO Smart Robot Car 3.0 Plus) ----
const int ENA = 5, IN1 = 7, IN2 = 8;    // car's LEFT side (tested 2026-12-04)
const int ENB = 6, IN3 = 9, IN4 = 11;   // car's RIGHT side
const int SERVO_PIN = 3, TRIG_PIN = A5, ECHO_PIN = A4;

// ---- Tuning ----
const int CRUISE_SPEED = 160;     // 0-255
const int TURN_SPEED   = 190;
const int STOP_CM      = 30;      // closer than this straight ahead: stop and look
const int SIDE_CM      = 20;      // closer than this at a diagonal: steer away
const int MS_PER_90    = 420;     // spin time for ~90 degrees; tune on your floor
const int CENTER = 90, RIGHT = 20, LEFT = 160;

Servo neck;

// ---- Motors: positive = forward, negative = backward ----
void side(int en, int inA, int inB, int speed, bool flipped) {
  bool fwd = (speed >= 0) != flipped;
  digitalWrite(inA, fwd ? HIGH : LOW);
  digitalWrite(inB, fwd ? LOW : HIGH);
  analogWrite(en, constrain(abs(speed), 0, 255));
}
void drive(int left, int right) {
  side(ENA, IN1, IN2, left, false);
  side(ENB, IN3, IN4, right, true);   // right side is wired the other way round
}
void stopCar() { drive(0, 0); }
void spinLeft(int ms)  { drive(-TURN_SPEED, TURN_SPEED); delay(ms); stopCar(); }
void spinRight(int ms) { drive(TURN_SPEED, -TURN_SPEED); delay(ms); stopCar(); }

// ---- Distance: median of 3 pings; no echo counts as "far" ----
long ping() {
  digitalWrite(TRIG_PIN, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  long us = pulseIn(ECHO_PIN, HIGH, 25000);
  return us == 0 ? 400 : us / 58;
}
long distanceCm() {
  long a = ping(); delay(10); long b = ping(); delay(10); long c = ping();
  return max(min(a, b), min(max(a, b), c));
}
long lookAt(int angle) {
  neck.write(angle);
  delay(250);
  return distanceCm();
}

void setup() {
  int pins[] = {ENA, ENB, IN1, IN2, IN3, IN4};
  for (int p : pins) pinMode(p, OUTPUT);
  stopCar();
  pinMode(TRIG_PIN, OUTPUT); pinMode(ECHO_PIN, INPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(9600);
  neck.attach(SERVO_PIN);
  neck.write(CENTER);
  for (int i = 0; i < 10; i++) {   // 5 s countdown, LED blinks
    digitalWrite(LED_BUILTIN, i % 2); delay(500);
  }
  randomSeed(analogRead(A0));
  Serial.println("Exploring");
}

int loops = 0;

void loop() {
  long ahead = lookAt(CENTER);

  // Every few steps, glance at the diagonals while rolling to catch corners.
  if (ahead > STOP_CM && ++loops % 4 == 0) {
    long dr = lookAt(55), dl = lookAt(125);
    neck.write(CENTER);
    if (dr < SIDE_CM && dr <= dl) { Serial.println("Corner on right, veer left");  spinLeft(MS_PER_90 / 3); }
    else if (dl < SIDE_CM)        { Serial.println("Corner on left, veer right");  spinRight(MS_PER_90 / 3); }
  }

  if (ahead > STOP_CM) {
    drive(CRUISE_SPEED, CRUISE_SPEED);
    return;
  }

  // Something ahead: stop, back off a little, look both ways.
  stopCar();
  Serial.print("Blocked at "); Serial.print(ahead); Serial.println(" cm, looking around");
  drive(-CRUISE_SPEED, -CRUISE_SPEED); delay(250); stopCar();

  long right = lookAt(RIGHT);
  long left  = lookAt(LEFT);
  neck.write(CENTER);
  Serial.print("left="); Serial.print(left); Serial.print(" right="); Serial.println(right);

  if (left < STOP_CM && right < STOP_CM) {
    Serial.println("Dead end, turning around");
    drive(-CRUISE_SPEED, -CRUISE_SPEED); delay(400);
    spinLeft(MS_PER_90 * 2);
  } else if (left > right) {
    spinLeft(MS_PER_90);
  } else if (right > left) {
    spinRight(MS_PER_90);
  } else {
    random(2) ? spinLeft(MS_PER_90) : spinRight(MS_PER_90);
  }
  delay(150);
}
