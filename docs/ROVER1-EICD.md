# ROVER1 electrical interface control document (EICD)

Defines every electrical and data interface of the robot rover: power, each connector's signals, timing,
and the command protocol used over Bluetooth and USB. Firmware revision: `sketches/robo_car`
(settings layout `MAGIC 0x5F`, 2026-12-05).

Status keys: **V** = verified on the rover, **A** = assumed from the kit design, not yet measured.

## 1. System overview

| Unit | Part | Role |
|---|---|---|
| Controller | ELEGOO UNO R3 clone (ATmega328P SMD, 16 MHz, 32 KB flash, 2 KB RAM, 1 KB EEPROM; Holtek HT42B534 USB-serial chip) | Runs the firmware. Same size and header positions as an Arduino UNO, different circuit inside |
| Shield | ELEGOO IO expansion board | Connectors for all modules |
| Motor driver | L298N dual H-bridge | Drives left and right motor pairs |
| Drive | 4 × DC gear motor 1:48 | Tank steering (pairs per side) |
| Ranging | HC-SR04 ultrasonic on a hobby servo | Scanning distance sensor ("radar") |
| Downward sensing | 3-channel IR line tracker | Reserved for edge/stair guard |
| Radio | ELEGOO BT16 Bluetooth LE module | Phone / Mac link |
| Power | 2S Li-ion pack, 7.4 V nominal (8.4 V full), 4000 mAh, USB charging | All power |

## 2. Power interfaces

| ID | Interface | Voltage | Notes | Status |
|---|---|---|---|---|
| P1 | Battery pack output | 7.4 V nominal, 8.4 V full | Pack switch → shield POWER_IN → diode D1 (M7) → Vin rail | V |
| P2 | Pack charging input | 5 V micro-USB | On the battery box; charging only, no data | V |
| P3 | L298N motor supply | Battery minus diode drop | Shield Vin rail via L298N_POWER; USB alone does not drive the motors | V (ELEGOO schematic) |
| P4 | 5 V logic rail | 5 V | From the UNO regulator (fed by Vin); feeds servo, HC-SR04, BLE, line tracker, IR receiver | V (ELEGOO schematic) |
| P5 | UNO USB-B | 5 V from host | Powers logic + servo + sensors, not motors | V |

Run time per the kit: about 2 hours (line-tracking mode).

### Measured ground speed (2026-12-05, hard floor, 3 s straight run from standstill)

| `speed` (PWM duty) | Distance in 3 s | Speed |
|---|---|---|
| 130 (51%, default) | 4 ft 8.5 in (1.43 m) | 1.6 ft/s (0.47 m/s) |
| 200 (78%) | 5 ft 8 in (1.73 m) | 1.9 ft/s (0.58 m/s) |
| 255 (100%) | ~8 ft (2.4 m), rover curved | ~2.7 ft/s (0.8 m/s), least certain |

**Sensor calibration, same day, later** (speed 130, trim 15, battery partly used; distance to a wall measured with `scan`):
1 s step = 29 cm, 2 s step = 62 cm, so about **33 cm/s (1.1 ft/s) steady, minus ~4 cm spin-up per step**. Slower than the
tape runs because of trim and battery. Turns: `turnms` 395 gives about 45° per step (8 steps ≈ 360°, ±15° on carpet);
at 250 ms a step was only 15–33°, and left steps were stronger than right until `turnbias` 35 evened them out. Tool: `tools/robo_seq.py` (timed command
sequences over BLE, phone page disconnected).

One default step (`move` 600 ms at speed 130) is about 11 in (28 cm), a little less in practice because of
spin-up. The rover drifts slightly left on long runs (right motors a bit stronger); the `trim` setting corrects it (firmware MAGIC 0x5D).

## 3. Signal interfaces (UNO pins)

| ID | Pin | Name | Dir | Electrical | Timing / behaviour | Status |
|---|---|---|---|---|---|---|
| S1 | D5 | ENA (left speed) | Out | 5 V PWM (Timer0, ~980 Hz) | Duty 0–255; motors stall below ~90 | V |
| S2 | D7 | IN1 (left) | Out | 5 V digital | Forward: IN1 HIGH, IN2 LOW | V |
| S3 | D8 | IN2 (left) | Out | 5 V digital | | V |
| S4 | D6 | ENB (right speed) | Out | 5 V PWM (Timer0) | Duty 0–255 | V |
| S5 | D9 | IN3 (right) | Out | 5 V digital | Forward: IN3 LOW, IN4 HIGH (reversed wiring) | V |
| S6 | D11 | IN4 (right) | Out | 5 V digital | | V |
| S7 | D3 | Servo | Out | 5 V servo pulse (Servo library, Timer1) | 90° straight ahead; lower angle = right | V |
| S8 | A5 | US TRIG | Out | 5 V digital | 10 µs pulse per ping | V |
| S9 | A4 | US ECHO | In | 5 V digital | Distance cm = echo µs / 58; timeout 20 ms (~3.4 m) | V |
| S10 | D0 | UART RX | In | 5 V TTL, 9600 8N1 | From BLE module TX (and USB chip) | V |
| S11 | D1 | UART TX | Out | 5 V TTL, 9600 8N1 | To BLE module RX (and USB chip) | V |
| S12 | D2 / D4 / D10 | Line L / M / R | In | 5 V digital | HIGH = no reflection (assumed: dark surface or no floor) | V (reads), A (polarity) |
| S13 | D12 | IR receiver | In | 5 V, active-low demodulated 38 kHz | NEC codes captured 2026-12-05; unused by current firmware | V |
| S14 | D13 | LED | Out | 5 V | Blinks during autostart countdown | V |
| S15 | A0–A3 | Spare | – | 5 V analog/digital | Reserved for IR obstacle sensors and bumpers | – |

### Constraints
- **S10/S11 are shared** between USB and the BLE module. Remove the BLE module for firmware uploads.
- The servo injects noise that corrupts S13 (IR). Do not rely on IR while the servo moves.
- No hardware link-loss signal from the BLE module to the UNO, so the firmware uses a software watchdog: no byte for
  `watchdog` s (default 3) while moving or in EXPLORE/FOLLOW = stop (PAUSED, `last: link lost, stopped`).

## 4. Bluetooth LE interface

| Item | Value | Status |
|---|---|---|
| Advertised name | `ELEGOO BT16` | V |
| Service | `0000ffe0-0000-1000-8000-00805f9b34fb` | V |
| Car → client | Characteristic `ffe1`, **notify** | V |
| Client → rover | Characteristic `ffe2`, **write without response** | V |
| Payload | Plain ASCII, forwarded to/from the UNO UART at 9600 baud | V |
| Packet size | Send in chunks of ≤ 20 bytes, ~20 ms apart | V |
| Connections | **One client at a time** (phone, Mac or Pi) | V |
| Range | ~10 m line of sight, less through walls | Typical BLE, not measured |

Clients in use: Chrome on Android (Web Bluetooth page), Mac (`robo`, Python + bleak).

## 5. Command protocol (UART, over BLE or USB)

- 9600 baud, 8N1. A command ends with `\n`, `\r` or `;` (several commands per line allowed: `speed 120; stop 30`).
- Case-insensitive. Max 39 characters per command.
- Replies are single lines ending in `\r\n`.

### 5.1 Commands

| Command | Effect | Reply |
|---|---|---|
| `go`, `g`, `explore` | Enter EXPLORE mode | `MODE EXPLORE` |
| `follow` | Enter FOLLOW mode | `MODE FOLLOW` |
| `pause`, `p` | Stop motors, centre sensor, PAUSED mode | `MODE PAUSED` |
| `fwd` / `back` | One drive step of `move` ms (enters MANUAL) | `OK step forward` / `OK step back` |
| `left` / `right` | One spin step of `turnms` ms | `OK step left` / `OK step right` |
| `faster` / `slower` | `speed` ± 10, saved | `OK speed = N` |
| `version` | Firmware release | `FW 1.0.0` |
| `hb` | Heartbeat: refreshes the link-loss watchdog | none |
| `scan` | Stop, sweep the sensor once (`sweepmin`–`sweepmax`, ~1.5 s), refresh the radar table | `SCAN <angle>:<cm> ...` then a status line (`last: scan done`) |
| `status`, `s` | One status line (5.2) | status line |
| `watch` / `watch off` | Status lines on (every 250 ms) / off | `OK watch on` / `OK watch off` |
| `show` | List all settings | one `name=value` line each |
| `<setting>` | Read one setting | `name = value` |
| `<setting> <n>` | Set and save (clamped to range) | `OK name = value` |
| `defaults` | Restore default settings | `OK settings back to defaults` |
| `help` | Command summary | one line |
| anything else | – | `? unknown: <word>  (type help)` |

Safety in MANUAL: `fwd` is refused if the ultrasonic sees something closer than 15 cm.

### 5.2 Status line

```
<MODE> left=<cm> ahead=<cm> right=<cm> floor=<L><M><R> speed=<n> last: <event>
```
- MODE: `EXPLORE`, `FOLLOW`, `MANUAL`, `PAUSED`.
- Distances: closest return in each zone; `300` means nothing in range. `ahead` is the nearest object
  actually inside the rover's path (`width` cm either side), from any sweep angle.
- floor: raw line-tracker bits.
- Events include `cruising`, `following`, `looking for you`, `step done`, `paused by command`,
  `Blocked`, `Stuck`, `Edge! (no floor ahead)`, `too close, won't drive forward`.

Unsolicited lines: `MODE <name>` on every mode change; `Blocked` / `Stuck` / `Edge! (no floor ahead)`
when the explorer starts an escape.

### 5.3 Settings (stored in EEPROM, survive power-off)

| Name | Default | Range | Meaning |
|---|---|---|---|
| speed | 130 | 60–255 | Top speed (PWM duty) |
| minspeed | 90 | 60–255 | Slowest creep near obstacles |
| slow | 100 | 20–200 | cm: start slowing when something is this close ahead |
| steer | 60 | 10–150 | cm: curve away from side objects this close |
| stop | 32 | 8–100 | cm: stop, back up and turn |
| clear | 55 | 20–200 | cm: stop spinning once this much space ahead |
| gain | 20 | 0–100 | Curve strength × 10 |
| turn | 180 | 80–255 | Spin-in-place speed |
| backup | 300 | 0–2000 | ms reversing before a turn |
| sweepmin / sweepmax | 30 / 150 | 0–90 / 90–180 | Radar sweep edges (degrees) |
| sweepstep | 6 | 3–30 | Degrees per radar step (max 25 angles) |
| stepms | 30 | 20–300 | ms per radar step |
| width | 20 | 5–50 | cm: half rover width + margin ("in my path") |
| stuck | 2000 | 500–10000 | ms of unchanged radar = stuck |
| follow | 30 | 15–80 | cm kept from the target in FOLLOW |
| edge | 0 | 0–1 | Stair/edge guard (off: polarity not floor-tested) |
| autostart | 0 | 0–1 | 1 = start exploring 5 s after power-on |
| move | 600 | 100–3000 | ms per forward/back step |
| turnms | 250 (set to 395 on the rover 2026-12-05) | 50–2000 | ms per left/right step; 395 ≈ 45° on this rover (calibrated) |
| trim | 0 | −30–30 | % power taken off one side to drive straight. + weakens the right side (steers right), − weakens the left |
| turnbias | 65 in firmware, set to 35 on the rover | −300–300 | ms added to right turn steps so they match left steps (calibrated 2026-12-05: 4 right + 4 left returns within ~9°) |
| watchdog | 3 | 0–30 | s of silence before the rover stops itself (0 = off). Armed only after the first byte is heard |

Changing the settings layout requires a new `MAGIC` value, which resets settings to defaults on first boot.

## 6. Mode behaviour (timing reference)

| Mode | Sensor | Motion |
|---|---|---|
| PAUSED | Centred, still | Motors off. Power-on default (autostart 0) |
| EXPLORE | Sweeps `sweepmin`–`sweepmax` in `sweepstep`° steps, `stepms` each | Speed scales from `minspeed` (at `stop`) to `speed` (at `slow`); curves away from sides; escape: stop, reverse `backup` ms, look at 20° and 160°, spin toward the more open side until 3 readings > `clear` (max 2.5 s) |
| FOLLOW | Scans 70–110° in 10° steps, ~45 ms each | Locks on the nearest return within 120 cm, holds `follow` cm (±5 cm dead band), turns to face; stops and shows "looking for you" when nothing is within 120 cm |
| MANUAL | Centred | One timed step per command, then stops |

Stuck detection (EXPLORE): every `stuck` ms the radar is compared to a snapshot. Stuck when ≤ 1 angle
changed by ≥ 5 cm while ≥ 3 angles see something, or when no angle hears any echo.

## 7. Software interfaces

| Component | Location | Interface |
|---|---|---|
| Firmware | `sketches/robo_car/robo_car.ino` | UART protocol (section 5) |
| Phone page | `web/index.html`, served by the server Pi at `http://YOUR-PI-IP:8088` | Web Bluetooth (section 4) |
| Page server | `pi/serve_nocache.py` via `robocar-web.service` on the Pi | HTTP :8088, no-cache headers, LAN only |
| Live loop (optional) | `POST /act {goal, scan, in_path, history}` on the page server -> `robo_llm.act()` | Observe-decide-act: the phone sends `scan`, the model picks one of fwd/back/left/right/done, the phone sends it; max 20 steps; any button or STOP ends it |
| Plain-English helper (optional) | `pi/robo_llm.py`, called by the page server: `GET /ask/health`, `POST /ask {"text"}` | Sends the text to Ollama on a local computer (`gemma4:latest`, ~2 s; address in `robocar.env`); returns only whitelisted commands (section 5.1 plus `wait N`), which the phone shows and runs over BLE. Off when the Mini is asleep |
| Mac CLI | `robo` (`robo.py`, `.venv` with bleak) | BLE (section 4); caches the device address in `.robo_device` |
| Build/upload | `~/.local/bin/arduino-cli`, FQBN `arduino:avr:uno`, port `/dev/cu.usbmodem00001` | USB |

An earlier Telegram-button version was retired on 2026-12-05 and is not part of this repository.


## Status line: wheel speeds (2026-12-05)

`watch` now streams status 4 times a second and includes `pwm=L,R`: the last commanded left/right motor speeds
(-255..255, before trim). The phone page turns these into an estimated pose in Explore/Follow
(speed ≈ (|pwm| − 40) × 0.4 cm/s per side; spin rate from turn + turnms). No encoders: the estimate drifts.
