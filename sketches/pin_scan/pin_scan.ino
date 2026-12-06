// Watches candidate pins and reports which ones flicker (IR receiver hunt).
const int pins[] = {2, 4, 10, 12, 13, A0, A1, A2, A3};
const char* names[] = {"D2", "D4", "D10", "D12", "D13", "A0", "A1", "A2", "A3"};
const int N = 9;
int last[N]; unsigned long changes[N];
void setup() {
  pinMode(5, OUTPUT); pinMode(6, OUTPUT); digitalWrite(5, LOW); digitalWrite(6, LOW);
  for (int i = 0; i < N; i++) { pinMode(pins[i], INPUT_PULLUP); last[i] = digitalRead(pins[i]); }
  Serial.begin(9600);
  Serial.println("pin scan ready");
}
unsigned long t = 0;
void loop() {
  for (int i = 0; i < N; i++) {
    int v = digitalRead(pins[i]);
    if (v != last[i]) { changes[i]++; last[i] = v; }
  }
  if (millis() - t > 1000) {
    t = millis();
    bool any = false;
    for (int i = 0; i < N; i++) if (changes[i]) {
      Serial.print(names[i]); Serial.print(":"); Serial.print(changes[i]); Serial.print(" ");
      changes[i] = 0; any = true;
    }
    if (any) Serial.println();
  }
}
