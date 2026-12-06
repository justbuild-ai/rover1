// Robo car: radar explorer + follow-me + manual driving, controlled over
// Bluetooth (phone page, robo on the Mac) or USB, 9600 baud. Settings saved on the car.
// (IR remote removed 2026-12-05: the servo's electrical noise garbles the IR receiver.)
//
//   go / explore    explore on its own        fwd / back      one step (setting "move", ms)
//   follow          follow me                 left / right    one turn (setting "turnms", ms)
//   pause (p)       stop everything
//   status (s)      what it sees, which mode  faster / slower   speed +/- 10
//   show            all settings              <setting> <n>     change a setting, e.g. "stop 30"
//   watch           live status 2x a second   defaults          reset settings
#include <Servo.h>
#include <EEPROM.h>
#include <avr/wdt.h>

// ---- Pins (ELEGOO Smart Robot Car 3.0 Plus, verified 2026-12-04/05) ----
const int ENA = 5, IN1 = 7, IN2 = 8;    // car's LEFT side
const int ENB = 6, IN3 = 9, IN4 = 11;   // car's RIGHT side (wired reversed)
const int SERVO_PIN = 3, TRIG_PIN = A5, ECHO_PIN = A4;
const int LINE_L = 2, LINE_M = 4, LINE_R = 10;   // downward IR sensors
const int CENTER = 90;

// ================= SETTINGS =================
struct Settings {
  byte magic;
  int speed, minspeed, slow, steer, stop, clear, gain, turn, backup;
  int sweepmin, sweepmax, sweepstep, stepms, width, stuck;
  int follow;     // cm: distance it keeps from you in follow-me mode
  int edge;       // 1 = stop at stairs/table edges (downward sensors), 0 = off
  int autostart;  // 1 = start exploring 5 s after power-on, 0 = wait for a command
  int move;       // ms one forward/back step lasts
  int turnms;     // ms one left/right turn lasts (~45 degrees at the default)
  int trim;       // % power taken off one side to drive straight: + = steer right (weakens right), - = steer left
  int turnbias;   // ms added to RIGHT turn steps (negative = shorter) so left and right steps match
  int watchdog;   // s without hearing anything before the car stops itself (0 = off)
};
#define FW_VERSION "1.2.1"   // firmware release (semantic versioning); MAGIC below is the settings layout
const byte MAGIC = 0x5F;  // 0x5F: added watchdog (2026-12-05)
// Defaults include the tuning done on 2026-12-04 (speed 130, stop 32 ...)
const Settings DEFAULTS = {MAGIC, 130, 90, 100, 60, 32, 55, 20, 180, 300,
                           30, 150, 6, 30, 20, 2000, 30, 0, 0, 600, 395, 15, 35, 3};
Settings cfg;

struct Field { const char* name; int* ptr; int lo; int hi; };
Field fields[] = {
  {"speed", &cfg.speed, 60, 255},       {"minspeed", &cfg.minspeed, 60, 255},
  {"slow", &cfg.slow, 20, 200},         {"steer", &cfg.steer, 10, 150},
  {"stop", &cfg.stop, 8, 100},          {"clear", &cfg.clear, 20, 200},
  {"gain", &cfg.gain, 0, 100},          {"turn", &cfg.turn, 80, 255},
  {"backup", &cfg.backup, 0, 2000},     {"sweepmin", &cfg.sweepmin, 0, 90},
  {"sweepmax", &cfg.sweepmax, 90, 180}, {"sweepstep", &cfg.sweepstep, 3, 30},
  {"stepms", &cfg.stepms, 20, 300},     {"width", &cfg.width, 5, 50},
  {"stuck", &cfg.stuck, 500, 10000},    {"follow", &cfg.follow, 15, 80},
  {"edge", &cfg.edge, 0, 1},            {"autostart", &cfg.autostart, 0, 1},
  {"move", &cfg.move, 100, 3000},       {"turnms", &cfg.turnms, 50, 2000},
  {"trim", &cfg.trim, -30, 30},        {"turnbias", &cfg.turnbias, -300, 300},
  {"watchdog", &cfg.watchdog, 0, 30},
};
const int N_FIELDS = sizeof(fields) / sizeof(fields[0]);

void loadSettings() {
  EEPROM.get(0, cfg);
  if (cfg.magic != MAGIC) { cfg = DEFAULTS; EEPROM.put(0, cfg); }
}
void saveSettings() { EEPROM.put(0, cfg); }

// ================= MODES =================
enum Mode { PAUSED, EXPLORE, FOLLOW, MANUAL };
Mode mode = PAUSED;
const char* modeName() {
  switch (mode) { case EXPLORE: return "EXPLORE"; case FOLLOW: return "FOLLOW";
                  case MANUAL: return "MANUAL"; default: return "PAUSED"; }
}
const char* lastEvent = "starting";

// ================= MOTORS =================
Servo neck;
void side(int en, int inA, int inB, int speed, bool flipped) {
  bool fwd = (speed >= 0) != flipped;
  digitalWrite(inA, fwd ? HIGH : LOW);
  digitalWrite(inB, fwd ? LOW : HIGH);
  analogWrite(en, constrain(abs(speed), 0, 255));
}
int lastL = 0, lastR = 0;   // last commanded wheel speeds (before trim), reported as pwm= for dead reckoning
void drive(int left, int right) {
  lastL = left; lastR = right;
  // trim evens out mismatched motors: weaken the stronger side by trim %
  if (cfg.trim > 0) right = (long)right * (100 - cfg.trim) / 100;
  if (cfg.trim < 0) left  = (long)left  * (100 + cfg.trim) / 100;
  side(ENA, IN1, IN2, left, false);
  side(ENB, IN3, IN4, right, true);
}
void stopCar() { drive(0, 0); }

// ================= SENSORS =================
long ping() {  // cm, or 0 when no echo came back
  digitalWrite(TRIG_PIN, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  return pulseIn(ECHO_PIN, HIGH, 20000) / 58;
}

// Downward sensors read HIGH when they see no floor (or a very dark surface).
bool edgeAhead() {
  return cfg.edge && digitalRead(LINE_L) && digitalRead(LINE_M) && digitalRead(LINE_R);
}

const int MAX_ANGLES = 25;
int nAngles;
int reading[MAX_ANGLES], snapshot[MAX_ANGLES];
byte misses[MAX_ANGLES];
int cos1000[MAX_ANGLES], sin1000[MAX_ANGLES];
int sweepIdx, sweepDir = 1;
int angleAt(int i) { return cfg.sweepmin + i * cfg.sweepstep; }

void clearRadar() { for (int i = 0; i < nAngles; i++) { reading[i] = 300; misses[i] = 0; } }

void setupRadar() {
  if (cfg.sweepmax <= cfg.sweepmin) cfg.sweepmax = cfg.sweepmin + cfg.sweepstep;
  nAngles = constrain((cfg.sweepmax - cfg.sweepmin) / cfg.sweepstep + 1, 2, MAX_ANGLES);
  for (int i = 0; i < nAngles; i++) {
    float off = (angleAt(i) - CENTER) * PI / 180.0;
    cos1000[i] = (int)(cos(off) * 1000);
    sin1000[i] = (int)(fabs(sin(off)) * 1000);
  }
  clearRadar();
  sweepIdx = nAngles / 2;
}

int filtered(int i) {
  long r = ping();
  if (r > 2 && r < 340) { misses[i] = 0; return r; }
  if (reading[i] < 100 && misses[i] < 3) { misses[i]++; return reading[i]; }
  misses[i]++;
  return 300;
}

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

// ================= MODE CHANGES =================
void setMode(int m) {
  mode = (Mode)m;
  stopCar();
  neck.write(CENTER);
  clearRadar();
  resetStuck();
  Serial.print(F("MODE ")); Serial.println(modeName());
}

// ================= STATUS =================
bool watching = false;
unsigned long lastWatch = 0, lastDiag = 0;
void printDiag();
void printStatus() {
  int r, c, l; zones(r, c, l);
  Serial.print(modeName());
  Serial.print(F(" left=")); Serial.print(l);
  Serial.print(F(" ahead=")); Serial.print(c);
  Serial.print(F(" right=")); Serial.print(r);
  Serial.print(F(" floor=")); Serial.print(digitalRead(LINE_L));
  Serial.print(digitalRead(LINE_M)); Serial.print(digitalRead(LINE_R));
  Serial.print(F(" pwm=")); Serial.print(lastL); Serial.print(','); Serial.print(lastR);
  Serial.print(F(" speed=")); Serial.print(cfg.speed);
  Serial.print(F(" last: ")); Serial.println(lastEvent);
}

// ================= MANUAL DRIVE STATE =================
enum Dir { NONE, FWD, BACK, LEFT, RIGHT };
byte manualDir = NONE;
unsigned long manualUntil = 0;  // one step: moves until this time, then stops

void refuseForward() {   // safety refusal: end the step and keep the reason visible (not "step done")
  stopCar(); manualDir = NONE; manualUntil = 0;
  lastEvent = "too close, won't drive forward";
  Serial.println(F("REFUSED forward: too close"));
}

void manualCommand(byte dir) {
  if (mode != MANUAL) setMode(MANUAL);
  if (dir == FWD) {                        // check before moving at all
    long d = ping();
    if (d > 2 && d < 15) { refuseForward(); return; }
  }
  manualDir = dir;
  long ms = dir == LEFT ? cfg.turnms : dir == RIGHT ? cfg.turnms + cfg.turnbias : cfg.move;
  manualUntil = millis() + max(50L, ms);
  Serial.print(F("OK step "));
  Serial.println(dir == FWD ? F("forward") : dir == BACK ? F("back") : dir == LEFT ? F("left") : F("right"));
}

// ================= SCAN (look around without moving) =================
// One slow sweep sweepmin..sweepmax while stopped; refreshes the radar table and prints
//   SCAN <angle>:<cm> ...   (servo angle: 90 = ahead, lower = right; 300 = nothing in range)
// then a normal status line. Used by the phone's observe-decide-act loop.
bool scanning = false;
void wait(unsigned long ms);
void printStatus();
void scanNow() {
  if (scanning) return;
  scanning = true;
  if (mode == EXPLORE || mode == FOLLOW) setMode(PAUSED);
  manualDir = NONE; manualUntil = 0;       // cancel any step in progress
  stopCar();
  Mode before = mode;
  for (int i = 0; i < nAngles && mode == before; i++) {
    neck.write(angleAt(i));
    wait(i == 0 ? 350 : 60);                // first move is long; then small steps
    long best = 0;
    for (int k = 0; k < 2; k++) {           // two pings, keep the closest real echo
      long d = ping();
      if (d > 2 && d < 340 && (best == 0 || d < best)) best = d;
      delay(8);
    }
    reading[i] = best ? best : 300; misses[i] = 0;
  }
  neck.write(CENTER);
  if (mode == before) {
    Serial.print(F("SCAN"));
    for (int i = 0; i < nAngles; i++) {
      Serial.print(' '); Serial.print(angleAt(i)); Serial.print(':'); Serial.print(reading[i]);
    }
    Serial.println();
    lastEvent = "scan done";
    printStatus();
  }
  scanning = false;
}

// ================= TEXT COMMANDS =================
char line[40];
byte lineLen = 0;

void handleCommand(char* cmd) {
  for (char* p = cmd; *p; p++) *p = tolower(*p);
  char* name = strtok(cmd, " =");
  char* val = strtok(NULL, " =");
  if (!name) return;

  if (!strcmp(name, "help")) {
    Serial.println(F("go | follow | pause | fwd back left right | scan | hb | faster slower | status | watch [off] | show | version | diag | reset | <setting> <value> | defaults"));
  } else if (!strcmp(name, "diag")) {
    printDiag();
  } else if (!strcmp(name, "reset")) {
    resetBoard();
  } else if (!strcmp(name, "version")) {
    Serial.print(F("FW ")); Serial.println(F(FW_VERSION));
  } else if (!strcmp(name, "show")) {
    for (int i = 0; i < N_FIELDS; i++) {
      Serial.print(fields[i].name); Serial.print(F("=")); Serial.println(*fields[i].ptr);
    }
  } else if (!strcmp(name, "pause") || !strcmp(name, "p")) {
    setMode(PAUSED); lastEvent = "paused by command";
  } else if (!strcmp(name, "go") || !strcmp(name, "g") || !strcmp(name, "explore")) {
    setMode(EXPLORE);
  } else if (!strcmp(name, "follow")) {
    setMode(FOLLOW);
  } else if (!strcmp(name, "hb")) {
    // heartbeat from the phone: only refreshes lastHeard (done in pollInputs), no reply
  } else if (!strcmp(name, "scan")) {
    scanNow();
  } else if (!strcmp(name, "status") || !strcmp(name, "s")) {
    printStatus();
  } else if (!strcmp(name, "fwd"))   { manualCommand(FWD);
  } else if (!strcmp(name, "back"))  { manualCommand(BACK);
  } else if (!strcmp(name, "left"))  { manualCommand(LEFT);
  } else if (!strcmp(name, "right")) { manualCommand(RIGHT);
  } else if (!strcmp(name, "faster") || !strcmp(name, "slower")) {
    cfg.speed = constrain(cfg.speed + (name[0] == 'f' ? 10 : -10), 60, 255);
    saveSettings();
    Serial.print(F("OK speed = ")); Serial.println(cfg.speed);
  } else if (!strcmp(name, "watch")) {
    watching = !(val && !strcmp(val, "off"));   // "watch" = on (every client sends it), "watch off" = off
    Serial.println(watching ? F("OK watch on") : F("OK watch off"));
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

// Listen to the remote and to Bluetooth/USB. Called constantly, even mid-manoeuvre.
unsigned long lastHeard = 0;   // millis() of the last byte received
bool heard = false;            // false = nothing heard since power-on (watchdog not armed)
void pollInputs() {
  while (Serial.available()) {
    char ch = Serial.read();
    lastHeard = millis(); heard = true;
    if (ch == '\n' || ch == '\r' || ch == ';') {
      if (lineLen) {   // copy out first: slow commands (scan) read new bytes while they run
        char cmd[sizeof(line)]; memcpy(cmd, line, lineLen); cmd[lineLen] = 0; lineLen = 0;
        handleCommand(cmd);
      }
    } else if (lineLen < sizeof(line) - 1) {
      line[lineLen++] = ch;
    }
  }
  feedWatchdog();
  if (watching && millis() - lastWatch > 250) { lastWatch = millis(); printStatus(); }
  if (watching && millis() - lastDiag > 2000) { lastDiag = millis(); printDiag(); }
}

void wait(unsigned long ms) {
  unsigned long t0 = millis();
  while (millis() - t0 < ms) pollInputs();
}

// ================= EXPLORE =================
void escape(const char* why) {
  lastEvent = why;
  Serial.println(why);
  stopCar(); wait(80);
  if (mode != EXPLORE) return;
  drive(-cfg.speed, -cfg.speed); wait(cfg.backup); stopCar();
  if (mode != EXPLORE) return;

  neck.write(20);  wait(300); long r = ping(); if (r == 0) r = 300;
  neck.write(160); wait(400); long l = ping(); if (l == 0) l = 300;
  neck.write(CENTER); wait(250);
  if (mode != EXPLORE) return;

  bool goLeft = l >= r;
  goLeft ? drive(-cfg.turn, cfg.turn) : drive(cfg.turn, -cfg.turn);
  unsigned long t0 = millis();
  int clearCount = 0;
  while (mode == EXPLORE && millis() - t0 < 2500) {
    long d = ping();
    if (d == 0) d = 300;
    clearCount = (d > cfg.clear) ? clearCount + 1 : 0;
    if (clearCount >= 3 && millis() - t0 > 250) break;
    wait(40);
  }
  wait(120);
  stopCar();
  clearRadar();
  resetStuck();
}

void exploreStep() {
  unsigned long t0 = millis();
  neck.write(angleAt(sweepIdx));
  wait(10);
  reading[sweepIdx] = filtered(sweepIdx);
  sweepIdx += sweepDir;
  if (sweepIdx <= 0 || sweepIdx >= nAngles - 1) {
    sweepDir = -sweepDir;
    sweepIdx = constrain(sweepIdx, 0, nAngles - 1);
  }
  while (millis() - t0 < (unsigned long)cfg.stepms) pollInputs();
  if (mode != EXPLORE) return;

  if (edgeAhead()) { escape("Edge! (no floor ahead)"); return; }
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

// ================= FOLLOW ME =================
// Looks at 5 angles in front, locks on to the closest thing (you), and keeps
// cfg.follow cm away: comes closer if you step back, backs off if you come closer.
const int FOLLOW_ANGLES[5] = {70, 80, 90, 100, 110};
int followDist[5] = {300, 300, 300, 300, 300};
byte followIdx = 0;
int followDir = 1;

void followStep() {
  neck.write(FOLLOW_ANGLES[followIdx]);
  wait(40);
  long d = ping();
  followDist[followIdx] = (d > 2 && d < 340) ? d : 300;
  followIdx += followDir;
  if (followIdx == 0 || followIdx == 4) followDir = -followDir;
  if (mode != FOLLOW) return;

  byte best = 2;
  for (byte i = 0; i < 5; i++) if (followDist[i] < followDist[best]) best = i;
  int dist = followDist[best];
  int angleOff = FOLLOW_ANGLES[best] - CENTER;   // positive = target is to the left

  if (dist > 120) { stopCar(); lastEvent = "looking for you"; return; }
  if (edgeAhead() && dist > cfg.follow) { stopCar(); lastEvent = "edge, not following"; return; }

  int err = dist - cfg.follow;
  int fwd = 0;
  if (err > 5)       fwd = constrain(cfg.minspeed + err * 2, cfg.minspeed, cfg.speed);
  else if (err < -5) fwd = -constrain(cfg.minspeed + (-err) * 3, cfg.minspeed, 170);

  if (fwd == 0 && abs(angleOff) >= 20) {   // in range but off to the side: turn to face
    int t = angleOff > 0 ? cfg.minspeed + 15 : -(cfg.minspeed + 15);
    drive(-t, t);
  } else {
    int t = angleOff * 3;
    drive(fwd - t, fwd + t);
  }
  lastEvent = "following";
}

// ================= MANUAL =================
void manualStep() {
  neck.write(CENTER);
  pollInputs();
  if (mode != MANUAL) return;
  if (millis() > manualUntil) {
    if (manualDir != NONE) { stopCar(); manualDir = NONE; lastEvent = "step done"; }
    return;
  }

  if (manualDir == FWD) {
    long d = ping();
    if (d > 2 && d < 15) { refuseForward(); return; }
    if (edgeAhead()) { stopCar(); manualDir = NONE; manualUntil = 0; lastEvent = "edge, won't drive forward"; Serial.println(F("REFUSED forward: edge")); return; }
    drive(cfg.speed, cfg.speed);
  } else if (manualDir == BACK)  drive(-cfg.speed, -cfg.speed);
  else if (manualDir == LEFT)    drive(-cfg.turn, cfg.turn);
  else if (manualDir == RIGHT)   drive(cfg.turn, -cfg.turn);
  lastEvent = "manual";
  wait(20);
}

// ================= BOARD HEALTH (1.2.0) =================
// Hardware watchdog: if the code stops checking in for 1 s, an interrupt stops the motors; if it is still
// stuck 1 s later, the chip resets. A "reset" command uses the same watchdog to restart the chip on purpose.
// The reset cause is kept in RAM that a reset does not clear (.noinit), so it can be reported after boot.
uint8_t bootFlags __attribute__((section(".noinit")));     // MCUSR copy, taken before anything else runs
uint16_t resetNote __attribute__((section(".noinit")));    // 0xC0DE = reset command, 0xD06F = watchdog stop
void earlyBoot() __attribute__((naked, used, section(".init3")));
void earlyBoot() { bootFlags = MCUSR; MCUSR = 0; wdt_disable(); }

ISR(WDT_vect) {            // first watchdog timeout: the code is stuck; stop the motors now
  analogWrite(ENA, 0); analogWrite(ENB, 0);
  resetNote = 0xD06F;      // the reset that follows is reported as a watchdog reset
}
void feedWatchdog() { wdt_reset(); WDTCSR |= _BV(WDIE); }   // re-arm the stop-the-motors interrupt too
void startWatchdog() { wdt_enable(WDTO_1S); WDTCSR |= _BV(WDIE); }

const __FlashStringHelper* resetCause = nullptr;   // set in readResetCause() at boot
void readResetCause() {
  if (resetNote == 0xC0DE) resetCause = F("reset command");
  else if (resetNote == 0xD06F) resetCause = F("watchdog (code stopped responding)");
  else if (bootFlags & _BV(WDRF)) resetCause = F("watchdog");
  else if (bootFlags & _BV(BORF)) resetCause = F("brown-out (supply dipped)");
  else if (bootFlags & _BV(EXTRF)) resetCause = F("reset button or USB");
  else if (bootFlags & _BV(PORF)) resetCause = F("power-on");
  else resetCause = F("power-on or reset button");   // some boot code clears the flags before the firmware runs
  resetNote = 0;
}

void resetBoard() {
  stopCar();
  Serial.println(F("OK resetting"));
  Serial.flush();
  resetNote = 0xC0DE;
  wdt_disable(); wdt_enable(WDTO_15MS);   // interrupt off: plain reset after 15 ms
  for (;;) {}
}

int readAdc() { ADCSRA |= _BV(ADSC); while (ADCSRA & _BV(ADSC)) {} return ADC; }
// Switching the ADC reference makes the AREF capacitor charge or discharge; readings taken before it settles
// are wrong (1.2.0 read ~105 C for this reason). Wait, throw away the first readings, then average.
long settledAdc(byte admux) {
  ADMUX = admux;
  delay(20);
  for (int i = 0; i < 4; i++) readAdc();
  long sum = 0;
  for (int i = 0; i < 8; i++) sum += readAdc();
  return sum / 8;
}
int chipTempC() {          // built-in sensor, uncalibrated (about +-10 C): use for trends
  return (int)((settledAdc(_BV(REFS1) | _BV(REFS0) | _BV(MUX3)) - 324.31) / 1.22);   // 1.1 V reference, channel 8
}
long supplyMv() {          // 5 V rail, measured against the 1.1 V internal reference
  return 1125300L / settledAdc(_BV(REFS0) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1));
}
int freeRam() { extern int __heap_start, *__brkval; int v; return (int)&v - (__brkval == 0 ? (int)&__heap_start : (int)__brkval); }

unsigned long loopCount = 0, loopT0 = 0;
unsigned int loopHz = 0;
void printDiag() {
  Serial.print(F("DIAG temp=")); Serial.print(chipTempC());
  Serial.print(F(" vcc=")); Serial.print(supplyMv());
  Serial.print(F(" loop=")); Serial.print(loopHz);
  Serial.print(F(" ram=")); Serial.print(freeRam());
  Serial.print(F(" up=")); Serial.print(millis() / 1000);
  Serial.print(F(" clock=")); Serial.print(F_CPU / 1000000UL);
  Serial.print(F(" reset: ")); Serial.println(resetCause);
}

// ================= MAIN =================
void setup() {
  int pins[] = {ENA, ENB, IN1, IN2, IN3, IN4};
  for (int p : pins) pinMode(p, OUTPUT);
  stopCar();
  pinMode(TRIG_PIN, OUTPUT); pinMode(ECHO_PIN, INPUT);
  pinMode(LINE_L, INPUT); pinMode(LINE_M, INPUT); pinMode(LINE_R, INPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(9600);
  Serial.print(F("FW ")); Serial.println(F(FW_VERSION));
  readResetCause();
  Serial.print(F("RESET ")); Serial.println(resetCause);
  startWatchdog();
  loadSettings();
  setupRadar();
  neck.attach(SERVO_PIN);
  neck.write(CENTER);
  Serial.println(F("Robo car ready. Commands: go, follow, pause, fwd/back/left/right, status."));
  if (cfg.autostart) {
    for (int i = 0; i < 10; i++) { digitalWrite(LED_BUILTIN, i % 2); wait(500); }
    if (mode == PAUSED) setMode(EXPLORE);
  }
}

// Fault protection: if the link goes quiet while the car is doing something, stop and wait.
// Only armed once something has been heard, so autostart without a phone still works.
void watchdogCheck() {
  if (!cfg.watchdog || !heard || mode == PAUSED) return;
  if (mode == MANUAL && manualDir == NONE) return;   // idle between steps: nothing to stop
  if (millis() - lastHeard > (unsigned long)cfg.watchdog * 1000UL) {
    setMode(PAUSED);
    lastEvent = "link lost, stopped";
    Serial.println(F("Link lost, stopped"));
  }
}

void loop() {
  feedWatchdog();
  loopCount++;
  if (millis() - loopT0 >= 2000) { loopHz = loopCount * 1000UL / (millis() - loopT0); loopCount = 0; loopT0 = millis(); }
  watchdogCheck();
  switch (mode) {
    case EXPLORE: exploreStep(); break;
    case FOLLOW:  followStep();  break;
    case MANUAL:  manualStep();  break;
    default:      stopCar(); neck.write(CENTER); pollInputs(); break;
  }
}
