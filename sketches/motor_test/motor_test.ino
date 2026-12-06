// Motor test: wheels must be OFF the ground. Runs once, then stops forever.
// Step 1: side A "forward"  Step 2: side A "backward"
// Step 3: side B "forward"  Step 4: side B "backward"
const int ENA = 5, ENB = 6, IN1 = 7, IN2 = 8, IN3 = 9, IN4 = 11;
const int SPEED = 150;  // 0-255

void allStop() { analogWrite(ENA, 0); analogWrite(ENB, 0); }

void step(const char* label, int en, int pinA, int a, int pinB, int b) {
  Serial.println(label);
  digitalWrite(pinA, a); digitalWrite(pinB, b);
  analogWrite(en, SPEED);
  delay(1500);
  allStop();
  delay(1500);
}

void setup() {
  int pins[] = {ENA, ENB, IN1, IN2, IN3, IN4};
  for (int p : pins) pinMode(p, OUTPUT);
  allStop();
  Serial.begin(9600);
  delay(3000);
  step("STEP 1: side A, direction 1", ENA, IN1, HIGH, IN2, LOW);
  step("STEP 2: side A, direction 2", ENA, IN1, LOW, IN2, HIGH);
  step("STEP 3: side B, direction 1", ENB, IN3, LOW, IN4, HIGH);
  step("STEP 4: side B, direction 2", ENB, IN3, HIGH, IN4, LOW);
  Serial.println("DONE");
}

void loop() {}
