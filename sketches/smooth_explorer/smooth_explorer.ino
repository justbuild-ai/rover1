// Smooth explorer (radar version): sweeps the sensor continuously while driving, curves away from obstacles early,
// slows down near things, and notices when it is stuck against something
// the ultrasonic sensor cannot see (chair legs, soft fabric, angled walls).
// Waits 5 seconds after power-on so you can put it on the floor.
#include <Servo.h>

// ---- Pins (ELEGOO Smart Robot Car 3.0 Plus, verified 2026-12-04) ----
const int ENA = 5, IN1 = 7, IN2 = 8;    // car's LEFT side
const int ENB = 6, IN3 = 9, IN4 = 11;   // car's RIGHT side (wired reversed)
const int SERVO_PIN = 3, TRIG_PIN = A5, ECHO_PIN = A4;

// ================= TUNING KNOBS =================
const int CRUISE_SPEED = 150;   // top speed in open space (0-255)
const int MIN_SPEED    = 95;    // slowest creep; below ~90 the motors may stall
const int SLOW_CM      = 80;    // start slowing + curving when something is this close ahead
const int STEER_CM     = 60;    // start curving away from things this close at the sides
const int STOP_CM      = 25;    // stop, back up and turn when this close ahead
const int CLEAR_CM     = 55;    // when turning in place, stop once this much space ahead
const float STEER_GAIN = 2.0;   // how hard it curves away (higher = sharper)
const int TURN_SPEED   = 180;   // speed when spinning in place
const int BACKUP_MS    = 300;   // how long it reverses before turning
const int SWEEP_MIN    = 30;    // radar sweep range (90 = straight ahead, lower = right)
const int SWEEP_MAX    = 150;
const int SWEEP_STEP   = 6;     // degrees per step
const int PATH_HALF_CM = 17;    // half the car's width plus margin: things inside this are "in my path"
const int STEP_MS      = 30;    // time per step (servo move + one ping)
const unsigned long STUCK_MS = 2000;  // no change ahead for this long = stuck
// =================================================

const int CENTER = 90;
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
  side(ENB, IN3, IN4, right, true);
}
void stopCar() { drive(0, 0); }

// ---- Distance ----
long ping() {  // cm, or 0 when no echo came back
  digitalWrite(TRIG_PIN, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  long us = pulseIn(ECHO_PIN, HIGH, 20000);
  return us / 58;
}

// Radar: one reading per sweep angle
const int N_ANGLES = (SWEEP_MAX - SWEEP_MIN) / SWEEP_STEP + 1;
long reading[N_ANGLES];
byte misses[N_ANGLES];
int sweepIdx = N_ANGLES / 2, sweepDir = 1;

void clearRadar() {
  for (int i = 0; i < N_ANGLES; i++) { reading[i] = 300; misses[i] = 0; }
}

// No echo usually means an angled or soft surface, not open space.
// If the last reading at this angle was close, hold it for a few misses.
long filtered(int i) {
  long r = ping();
  if (r > 2 && r < 340) { misses[i] = 0; return r; }
  if (reading[i] < 100 && misses[i] < 3) { misses[i]++; return reading[i]; }
  misses[i]++;
  return 300;
}

// Precomputed geometry for each sweep angle
float cosA[N_ANGLES], sinA[N_ANGLES];
void setupGeometry() {
  for (int i = 0; i < N_ANGLES; i++) {
    float off = (SWEEP_MIN + i * SWEEP_STEP - CENTER) * PI / 180.0;
    cosA[i] = cos(off);
    sinA[i] = fabs(sin(off));
  }
}

// r / l: closest thing on the right (<80 deg) / left (>100 deg) side.
// c: how far ahead the nearest thing actually IN THE CAR'S PATH is,
//    using every angle (a chair leg seen at 40 deg can still be in the way).
void zones(long &r, long &c, long &l) {
  r = c = l = 300;
  for (int i = 0; i < N_ANGLES; i++) {
    int a = SWEEP_MIN + i * SWEEP_STEP;
    long d = reading[i];
    if (a < 80) r = min(r, d);
    else if (a > 100) l = min(l, d);
    if (d * sinA[i] < PATH_HALF_CM) c = min(c, (long)(d * cosA[i]));
  }
}

// ---- Stuck detection ----
// Take a snapshot of the whole radar, and 2 s later compare. If the car were really
// moving, readings at several angles would have changed. Two ways to be "stuck":
//  - almost nothing changed even though it can see things around it
//  - it hears no echo at all, at any angle (pressed against soft fabric does this)
long snapshot[N_ANGLES];
unsigned long windowStart = 0;
void resetStuck() {
  for (int i = 0; i < N_ANGLES; i++) snapshot[i] = reading[i];
  windowStart = millis();
}
bool isStuck() {
  if (millis() - windowStart < STUCK_MS) return false;
  int changed = 0, heard = 0;
  for (int i = 0; i < N_ANGLES; i++) {
    if (labs(reading[i] - snapshot[i]) >= 5) changed++;
    if (reading[i] < 300) heard++;
  }
  resetStuck();
  return (heard >= 3 && changed <= 1) || heard == 0;
}

// ---- Escape: back up, look wide, spin toward the open side until clear ----
void escape(const char* why) {
  Serial.println(why);
  stopCar(); delay(80);
  drive(-CRUISE_SPEED, -CRUISE_SPEED); delay(BACKUP_MS); stopCar();

  neck.write(20);  delay(300); long r = ping(); if (r == 0) r = 300;
  neck.write(160); delay(400); long l = ping(); if (l == 0) l = 300;
  neck.write(CENTER); delay(250);
  bool goLeft = l >= r;
  Serial.print("  left="); Serial.print(l); Serial.print(" right="); Serial.print(r);
  Serial.println(goLeft ? " -> turning left" : " -> turning right");

  goLeft ? drive(-TURN_SPEED, TURN_SPEED) : drive(TURN_SPEED, -TURN_SPEED);
  unsigned long t0 = millis();
  int clearCount = 0;
  while (millis() - t0 < 2500) {
    long d = ping();
    if (d == 0) d = 300;
    clearCount = (d > CLEAR_CM) ? clearCount + 1 : 0;
    if (clearCount >= 3 && millis() - t0 > 250) break;
    delay(40);
  }
  delay(120);  // a little extra so the car's body clears the corner too
  stopCar();

  clearRadar();
  resetStuck();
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
  clearRadar();
  setupGeometry();
  for (int i = 0; i < 10; i++) { digitalWrite(LED_BUILTIN, i % 2); delay(500); }
  Serial.println("Smooth explorer running");
  resetStuck();
}

void loop() {
  // One radar step: move the sensor a few degrees, take one reading.
  unsigned long t0 = millis();
  neck.write(SWEEP_MIN + sweepIdx * SWEEP_STEP);
  delay(10);
  reading[sweepIdx] = filtered(sweepIdx);
  sweepIdx += sweepDir;
  if (sweepIdx <= 0 || sweepIdx >= N_ANGLES - 1) sweepDir = -sweepDir;
  while (millis() - t0 < STEP_MS) {}

  long r, c, l;
  zones(r, c, l);

  // Something in the car's path too close: stop and turn.
  if (c < STOP_CM) { escape("Blocked"); return; }
  if (isStuck()) { escape("Stuck (probably bumped something I can't see)"); return; }

  // Slow down as things get closer ahead.
  int speed = map(constrain(c, STOP_CM, SLOW_CM), STOP_CM, SLOW_CM, MIN_SPEED, CRUISE_SPEED);

  // Things at the sides push the car away; positive steer = curve left.
  float pushFromRight = r < STEER_CM ? STEER_CM - r : 0;
  float pushFromLeft  = l < STEER_CM ? STEER_CM - l : 0;
  float steer = (pushFromRight - pushFromLeft) * STEER_GAIN;

  // Something ahead but not close yet: start curving toward the more open side.
  if (c < SLOW_CM) steer += (l >= r ? 1 : -1) * (SLOW_CM - c) * STEER_GAIN * 0.5;

  int st = constrain((int)steer, -speed, speed);
  drive(speed - st, speed + st);
}
