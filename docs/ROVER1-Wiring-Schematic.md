# ROVER1 wiring schematic

Block-level schematic of the ELEGOO Smart Robot Car Kit 3.0 Plus as built and tested on 2026-12-04/05.
The KiCad version is `kicad/robo-car-reference/` (PDF: `robo-car-reference.pdf`). Pin assignments come from the firmware and were confirmed
on the real rover (see "Verified" column). The power path and shield connector orders come from ELEGOO's published shield schematic.

Companion documents: [ROVER1-EICD.md](ROVER1-EICD.md) (every interface in detail) and
[ROVER1-User-Guide.md](ROVER1-User-Guide.md).

## Block diagram

```mermaid
flowchart LR
  BAT["Battery pack<br/>2S Li-ion 7.4–8.4 V, 4000 mAh<br/>switch + micro-USB charging"]
  EXP["IO expansion board<br/>(shield on the UNO)"]
  UNO["ELEGOO UNO R3<br/>ATmega328P, 5 V logic"]
  DRV["L298N motor driver"]
  ML["Left motors<br/>front + rear in parallel<br/>DC gear 1:48"]
  MR["Right motors<br/>front + rear in parallel<br/>DC gear 1:48"]
  SRV["SG90-class servo<br/>(sensor neck)"]
  US["HC-SR04 ultrasonic<br/>on the servo"]
  BLE["Bluetooth LE module<br/>ELEGOO BT16"]
  LT["Line tracker<br/>3 × IR reflective, facing down"]
  IR["IR receiver<br/>(on expansion board, unused)"]
  USB["USB-B<br/>to Mac (uploads, serial)"]
  PHONE["Phone (Chrome page)<br/>or Mac (robo)"]

  BAT -- "7.4 V" --> EXP
  EXP -- "motor supply" --> DRV
  UNO --- EXP
  EXP -- "ENA D5, IN1 D7, IN2 D8<br/>ENB D6, IN3 D9, IN4 D11" --> DRV
  DRV -- "OUT1/OUT2" --> ML
  DRV -- "OUT3/OUT4" --> MR
  EXP -- "D3 PWM, 5 V, GND" --> SRV
  EXP -- "TRIG A5, ECHO A4, 5 V, GND" --> US
  EXP -- "D0 RX / D1 TX, 5 V, GND" --> BLE
  EXP -- "D2 L, D4 M, D10 R, 5 V, GND" --> LT
  IR -. "D12" .-> EXP
  USB --- UNO
  BLE <-. "BLE, ~10 m" .-> PHONE
```

## Connection table (signal level)

| From (UNO pin) | To | Signal | Direction | Verified |
|---|---|---|---|---|
| D5 (PWM) | L298N ENA | Left-side speed, 0–255 PWM | Out | Yes, 2026-12-04 motor test |
| D7 | L298N IN1 | Left direction A (HIGH = forward) | Out | Yes |
| D8 | L298N IN2 | Left direction B (LOW = forward) | Out | Yes |
| D6 (PWM) | L298N ENB | Right-side speed, 0–255 PWM | Out | Yes |
| D9 | L298N IN3 | Right direction A (LOW = forward) | Out | Yes |
| D11 | L298N IN4 | Right direction B (HIGH = forward) | Out | Yes |
| D3 (PWM) | Servo signal | 50 Hz servo pulse, 90° = straight ahead | Out | Yes, sweep observed |
| A5 | HC-SR04 TRIG | 10 µs trigger pulse | Out | Yes, distances read |
| A4 | HC-SR04 ECHO | Echo pulse, 58 µs per cm | In | Yes |
| D0 (RX) | BLE module TX | UART 9600 8N1, rover receives | In | Yes, commands over BLE |
| D1 (TX) | BLE module RX | UART 9600 8N1, rover sends | Out | Yes |
| D2 | Line tracker L | Digital, HIGH = no reflection | In | Read only, polarity not floor-tested |
| D4 | Line tracker M | Digital | In | Read only |
| D10 | Line tracker R | Digital | In | Read only |
| D12 | IR receiver | 38 kHz demodulated IR (NEC remote) | In | Yes, 2026-12-05; **no longer used** |
| D13 | On-board LED | Start-up blink (autostart only) | Out | Yes |
| A0, A1, A2, A3 | Free (expansion headers) | Reserved: IR obstacle sensors, bumpers | – | Free |

The **right side is wired in reverse** relative to the left, so "forward" uses opposite IN polarity on
each side. Front and rear motors on each side share one L298N channel, so the rover steers like a tank.

## Power (from ELEGOO's shield schematic, SmartCar-V3.01)

```
Battery 7.4–8.4 V ──[pack switch]──► shield POWER_IN (GND / Vin)
                                       └─► diode D1 (M7, reverse-polarity protection) ─► Vin rail
Vin rail ──► UNO VIN ──► UNO 5 V regulator ──► +5V rail
Vin rail ──► shield L298N_POWER (Vin / GND) ──► L298N module 12 V input (motor supply)
+5V rail ──► servo, HC-SR04, BLE module, line tracker, IR receiver, shield LEDs
USB (from Mac) ──► UNO +5V rail only (logic, servo, sensors; NOT the motors)
```

The L298N module's own 5 V regulator output is not wired to the shield (L298N_CONTROL carries only the
six signal lines). Source: `docs/vendor-elegoo/ELEGOO Smart Car Shield V3.0 Plus.pdf`, page 3.

## Shield connector pin orders (ELEGOO schematic numbering)

| Shield header | Pins |
|---|---|
| ① Line tracking (P7) | 1 D2 (L), 2 D4 (M), 3 D10 (R), 4 +5V, 5 GND |
| ② Servo (P12) | 1 D3, 2 +5V, 3 GND |
| ③ L298N_POWER | 1 Vin, 2 GND |
| ④ L298N_CONTROL (P1) | 1 D5, 2 D7, 3 D8, 4 D9, 5 D11, 6 D6 |
| ⑤ Ultrasonic (P17) | 1 +5V, 2 A5 (TRIG), 3 A4 (ECHO), 4 GND |
| ⑥ IR receiver (on board) | 12, GND, +5V |
| ⑦ Bluetooth UART (P18) | 1 D1/TX (printed "TXD", square pad), 2 D0/RX (printed "RXD"), 3 GND, 4 +5V. The printed names are the UNO's signals; the module crosses them internally (its RXD receives D1). |

## Serial port sharing (important)

D0/D1 are shared between the USB-serial chip and the BLE module. With the BLE module plugged in,
uploads fail ("programmer is not responding / not in sync") and USB serial is unreliable.
**Remove the BLE module before every firmware upload.** See the user guide.

## Known electrical issue

The servo motor puts electrical noise on the board that the IR receiver decodes as junk
(measured 2026-12-05: about 15 junk IR frames per second while the servo sweeps, 0 with the servo still
and the ultrasonic pinging). This is why IR remote control was removed. A 100 Ω + 4.7 µF RC filter
on the IR receiver's supply would likely fix it if the remote is ever wanted again.

## Planned additions

| Part | Connects to | Purpose |
|---|---|---|
| 2 × IR obstacle sensor (FC-51) | A0, A1 | See low and thin objects (chair bases, legs) |
| 2 × lever micro-switch bumpers | A2, A3 (INPUT_PULLUP) | Instant bump detection |
| Pi Zero 2 W + Camera Module 3 | UNO USB | Wi-Fi range, camera vision ("find the dog") |
| MPU6050 gyro, VL53L1X laser ranger, wheel encoders | Pi Zero GPIO (3.3 V, I²C + digital) | Heading, mapping, better ranging |
