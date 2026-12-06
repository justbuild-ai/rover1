// Power check: WHEELS OFF THE GROUND. Both sides full speed 2 s, off 2 s, forever.
const int ENA = 5, ENB = 6, IN1 = 7, IN2 = 8, IN3 = 9, IN4 = 11;
void setup() {
  int pins[] = {ENA, ENB, IN1, IN2, IN3, IN4};
  for (int p : pins) pinMode(p, OUTPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);  digitalWrite(IN4, HIGH);
}
void loop() {
  digitalWrite(LED_BUILTIN, HIGH);
  digitalWrite(ENA, HIGH); digitalWrite(ENB, HIGH);
  delay(2000);
  digitalWrite(LED_BUILTIN, LOW);
  digitalWrite(ENA, LOW); digitalWrite(ENB, LOW);
  delay(2000);
}
