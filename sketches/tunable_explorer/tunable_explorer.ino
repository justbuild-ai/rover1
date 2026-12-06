// Tunable explorer: the radar-sweep explorer, with every setting changeable
// live over Bluetooth (or the USB cable) and saved on the car.
//
// Commands (one per line, 9600 baud):
//   help                 list commands
//   show                 list all settings and their values
//   <setting> <value>    change a setting, e.g. "stop 30" (saved automatically)
//   pause / go           stop driving / start driving
//   status               what the radar sees right now
//   watch                toggle a live status line twice a second
//   defaults             put every setting back to the original values
#include <Servo.h>
#include <EEPROM.h>

// ---- Pins (ELEGOO Smart Robot Car 3.0 Plus, verified 2026-12-04) ----
const int ENA = 5, IN1 = 7, IN2 = 8;    // car's LEFT side
const int ENB = 6, IN3 = 9, IN4 = 11;   // car's RIGHT side (wired reversed)
const int SERVO_PIN = 3, TRIG_PIN = A5, ECHO_PIN = A4;
const int CENTER = 90;

// ================= SETTINGS =================
struct Settings {
  byte magic;
  int speed;      // top speed in open space (0-255)
  int minspeed;   // slowest creep near obstacles
  int slow;       // cm: start slowing + curving when something is this close ahead
  int steer;      // cm: start curving away from things this close at the sides
  int stop;       // cm: stop, back up and turn when this close ahead
  int clear;      // cm: when turning in place, stop once this much space ahead
  int gain;       // how hard it curves away, x10 (20 = 2.0)
  int turn;       // speed when spinning in place
  int backup;     // ms reversing before a turn
  int sweepmin;   // radar sweep range in degrees (90 = straight, lower = right)
  int sweepmax;
  int sweepstep;  // degrees per radar step
  int stepms;     // ms per radar step
  int width;      // cm: half the car's width plus margin ("in my path")
  int stuck;      // ms with no change before deciding it's stuck
};
const byte MAGIC = 0x5A;
const Settings DEFAULTS = {MAGIC, 150, 95, 80, 60, 25, 55, 20, 180, 300,
                           30, 150, 6, 30, 17, 2000};
Settings cfg;

struct Field { const char* name; int* ptr; int lo; int hi; };
Field fields[] = {
  {"speed",     &cfg.speed,     60, 255},
  {"minspeed",  &cfg.minspeed,  60, 255},
  {"slow",      &cfg.slow,      20, 200},
  {"steer",     &cfg.steer,     10, 150},
  {"stop",      &cfg.stop,      8,  100},
  {"clear",     &cfg.clear,     20, 200},
  {"gain",      &cfg.gain,      0,  100},
  {"turn",      &cfg.turn,      80, 255},
  {"backup",    &cfg.backup,    0,  2000},
  {"sweepmin",  &cfg.sweepmin,  0,  90},
  {"sweepmax",  &cfg.sweepmax,  90, 180},
  {"sweepstep", &cfg.sweepstep, 3,  30},
  {"stepms",    &cfg.stepms,    20, 300},
  {"width",     &cfg.width,     5,  50},
  {"stuck",     &cfg.stuck,     500, 10000},
};
const int N_FIELDS = sizeof(fields) / sizeof(fields[0]);

void loadSettings() {
  EEPROM.get(0, cfg);
  if (cfg.magic != MAGIC) { cfg = DEFAULTS; EEPROM.put(0, cfg); }
}
void saveSettings() { EEPROM.put(0, cfg); }

// ================= MOTORS =================
Servo neck;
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

// ================= RADAR =================
long ping() {  // cm, or 0 when no echo came back
  digitalWrite(TRIG_PIN, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  return pulseIn(ECHO_PIN, HIGH, 20000) / 58;
}

const int MAX_ANGLES = 41;
int nAngles;
int reading[MAX_ANGLES], snapshot[MAX_ANGLES];
byte misses[MAX_ANGLES];
int cos1000[MAX_ANGLES], sin1000[MAX_ANGLES];  // geometry, scaled x1000
int sweepIdx, sweepDir = 1;

int angleAt(int i) { return cfg.sweepmin + i * cfg.sweepstep; }

void setupRadar() {
  if (cfg.sweepmax <= cfg.sweepmin) cfg.sweepmax = cfg.sweepmin + cfg.sweepstep;
  nAngles = (cfg.sweepmax - cfg.sweepmin) / cfg.sweepstep + 1;
  if (nAngles > MAX_ANGLES) nAngles = MAX_ANGLES;
  if (nAngles < 2) nAngles = 2;
  for (int i = 0; i < nAngles; i++) {
    float off = (angleAt(i) - CENTER) * PI / 180.0;
    cos1000[i] = (int)(cos(off) * 1000);
    sin1000[i] = (int)(fabs(sin(off)) * 1000);
    reading[i] = 300; misses[i] = 0;
  }
  sweepIdx = nAngles / 2;
}

// No echo usually means an angled or soft surface, not open space.
int filtered(int i) {
  long r = ping();
  if (r > 2 && r < 340) { misses[i] = 0; return r; }
  if (reading[i] < 100 && misses[i] < 3) { misses[i]++; return reading[i]; }
  misses[i]++;
  return 300;
}

// r / l: closest thing on the right / left side.
// c: distance to the nearest thing actually in the car's path.
void zones(int &r, int &c, int &l) {
  r = c = l = 300;
  for (int i = 0; i < nAngles; i++) {
    int a = angleAt(i), d = reading[i];
    if (a < 80) r = min(r, d);
    else if (a > 100) l = min(l, d);
    if ((long)d * sin1000[i] < (long)cfg.width * 1000)
      c = min(c, (int)((long)d * cos1000[i] / 1000));
  }
}

// ================= STUCK DETECTION =================
unsigned long windowStart = 0;
void resetStuck() {
  for (int i = 0; i < nAngles; i++) snapshot[i] = reading[i];
  windowStart = millis();
}
bool isStuck() {
  if (millis() - windowStart < (unsigned long)cfg.stuck) return false;
  int changed = 0, heard = 0;
  for (int i = 0; i < nAngles; i++) {
    if (abs(reading[i] - snapshot[i]) >= 5) changed++;
    if (reading[i] < 300) heard++;
  }
  resetStuck();
  return (heard >= 3 && changed <= 1) || heard == 0;
}

// ================= STATE =================
bool running = true;
bool watching = false;
unsigned long lastWatch = 0;
const char* lastEvent = "starting";

void printStatus() {
  int r, c, l; zones(r, c, l);
  Serial.print(running ? "DRIVING" : "PAUSED");
  Serial.print(F(" left=")); Serial.print(l);
  Serial.print(F(" ahead=")); Serial.print(c);
  Serial.print(F(" right=")); Serial.print(r);
  Serial.print(F(" last: ")); Serial.println(lastEvent);
}

// ================= COMMANDS =================
char line[40];
byte lineLen = 0;

void showSettings() {
  for (int i = 0; i < N_FIELDS; i++) {
    Serial.print(fields[i].name); Serial.print(F("=")); Serial.println(*fields[i].ptr);
  }
}

void handleCommand(char* cmd) {
  for (char* p = cmd; *p; p++) *p = tolower(*p);
  char* name = strtok(cmd, " =");
  char* val = strtok(NULL, " =");
  if (!name) return;

  if (!strcmp(name, "help")) {
    Serial.println(F("Commands: show | <setting> <value> | pause | go | status | watch | defaults"));
    Serial.println(F("Example: stop 30   (stop when 30 cm from things)"));
  } else if (!strcmp(name, "show")) {
    showSettings();
  } else if (!strcmp(name, "pause") || !strcmp(name, "p")) {
    running = false; stopCar(); neck.write(CENTER); Serial.println(F("OK paused"));
  } else if (!strcmp(name, "go") || !strcmp(name, "g")) {
    running = true; for (int i = 0; i < nAngles; i++) reading[i] = 300; resetStuck();
    Serial.println(F("OK driving"));
  } else if (!strcmp(name, "status") || !strcmp(name, "s")) {
    printStatus();
  } else if (!strcmp(name, "watch")) {
    watching = !watching; Serial.println(watching ? F("OK watch on") : F("OK watch off"));
  } else if (!strcmp(name, "defaults")) {
    cfg = DEFAULTS; saveSettings(); setupRadar(); resetStuck();
    Serial.println(F("OK settings back to defaults"));
  } else {
    for (int i = 0; i < N_FIELDS; i++) {
      if (strcmp(name, fields[i].name)) continue;
      if (!val) { Serial.print(name); Serial.print(F(" = ")); Serial.println(*fields[i].ptr); return; }
      int v = constrain(atoi(val), fields[i].lo, fields[i].hi);
      *fields[i].ptr = v;
      saveSettings();
      if (!strncmp(name, "sweep", 5)) { setupRadar(); resetStuck(); }
      Serial.print(F("OK ")); Serial.print(name); Serial.print(F(" = ")); Serial.println(v);
      return;
    }
    Serial.print(F("? unknown: ")); Serial.print(name); Serial.println(F("  (type help)"));
  }
}

void pollSerial() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r' || ch == ';') {
      if (lineLen) { line[lineLen] = 0; handleCommand(line); lineLen = 0; }
    } else if (lineLen < sizeof(line) - 1) {
      line[lineLen++] = ch;
    }
  }
  if (watching && millis() - lastWatch > 500) { lastWatch = millis(); printStatus(); }
}

// Delay that still listens for commands.
void wait(unsigned long ms) {
  unsigned long t0 = millis();
  while (millis() - t0 < ms) pollSerial();
}

// ================= ESCAPE =================
void escape(const char* why) {
  lastEvent = why;
  Serial.println(why);
  stopCar(); wait(80);
  drive(-cfg.speed, -cfg.speed); wait(cfg.backup); stopCar();
  if (!running) return;

  neck.write(20);  wait(300); long r = ping(); if (r == 0) r = 300;
  neck.write(160); wait(400); long l = ping(); if (l == 0) l = 300;
  neck.write(CENTER); wait(250);
  bool goLeft = l >= r;

  if (running) {
    goLeft ? drive(-cfg.turn, cfg.turn) : drive(cfg.turn, -cfg.turn);
    unsigned long t0 = millis();
    int clearCount = 0;
    while (running && millis() - t0 < 2500) {
      long d = ping();
      if (d == 0) d = 300;
      clearCount = (d > cfg.clear) ? clearCount + 1 : 0;
      if (clearCount >= 3 && millis() - t0 > 250) break;
      wait(40);
    }
    wait(120);
    stopCar();
  }
  for (int i = 0; i < nAngles; i++) { reading[i] = 300; misses[i] = 0; }
  resetStuck();
}

// ================= MAIN =================
void setup() {
  int pins[] = {ENA, ENB, IN1, IN2, IN3, IN4};
  for (int p : pins) pinMode(p, OUTPUT);
  stopCar();
  pinMode(TRIG_PIN, OUTPUT); pinMode(ECHO_PIN, INPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(9600);
  loadSettings();
  setupRadar();
  neck.attach(SERVO_PIN);
  neck.write(CENTER);
  for (int i = 0; i < 10; i++) { digitalWrite(LED_BUILTIN, i % 2); wait(500); }
  Serial.println(F("Tunable explorer ready. Type help."));
  resetStuck();
}

void loop() {
  // Paused: sensor faces straight ahead and holds still; just listen for commands.
  if (!running) {
    stopCar();
    neck.write(CENTER);
    pollSerial();
    return;
  }

  unsigned long t0 = millis();
  neck.write(angleAt(sweepIdx));
  wait(10);
  reading[sweepIdx] = filtered(sweepIdx);
  sweepIdx += sweepDir;
  if (sweepIdx <= 0 || sweepIdx >= nAngles - 1) {
    sweepDir = -sweepDir;
    sweepIdx = constrain(sweepIdx, 0, nAngles - 1);
  }
  while (millis() - t0 < (unsigned long)cfg.stepms) pollSerial();
  if (!running) return;

  int r, c, l;
  zones(r, c, l);

  if (c < cfg.stop) { escape("Blocked"); return; }
  if (isStuck()) { escape("Stuck"); return; }

  int speed = map(constrain(c, cfg.stop, cfg.slow), cfg.stop, cfg.slow, cfg.minspeed, cfg.speed);
  float g = cfg.gain / 10.0;
  float pushFromRight = r < cfg.steer ? cfg.steer - r : 0;
  float pushFromLeft  = l < cfg.steer ? cfg.steer - l : 0;
  float steer = (pushFromRight - pushFromLeft) * g;
  if (c < cfg.slow) steer += (l >= r ? 1 : -1) * (cfg.slow - c) * g * 0.5;

  int st = constrain((int)steer, -speed, speed);
  drive(speed - st, speed + st);
  lastEvent = "cruising";
}
