# ROVER1 electrical interface control document (EICD)

## Document control

| Field | Value |
|---|---|
| Document | ROVER1-ICD-001 |
| Revision | F |
| Date | 2026-12-06 |
| Status | Released for v1.5.0, pending owner sign-off |
| Applies to | Rover firmware 1.2.1 (settings layout `0x5F`), phone page 1.7.1, helper 1.8.0, camera page 0.8.0 |
| Prepared by | S. Puscau, with Claude (AI-assisted) |
| Approved by | Pending |

### Revision history

| Rev | Date | Change |
|---|---|---|
| A | 2026-12-05 | First issue, informal: power, pins, BLE, command protocol, settings (firmware layouts `0x5D` to `0x5F`) |
| B | 2026-12-05 | Restructured as a formal ICD for release 1.0.0: document control, interface register, data dictionary, timing, error handling, HTTP interfaces, verification matrix. Corrected default values (turnms, trim, turnbias) and status line format (`pwm`) |
| C | 2026-12-05 | Firmware 1.0.1: forward refusal checked before a step starts, ends the step and replies `REFUSED forward: too close` / `REFUSED forward: edge`; the event is no longer overwritten by `step done` |
| D | 2026-12-05 | Firmware 1.2.0: hardware watchdog, `reset` and `diag` commands, `RESET` and `DIAG` lines |
| E | 2026-12-05 | One source per fact: verification evidence by test ID, open items in the issues log, measurements moved to the systems engineering notes (appendix A now lists planning constants only) |
| F | 2026-12-06 to 07 | Optional camera (`/frame/analysed` added for helper 1.6.0): camera page (IF-C), object detector API (IF-V), new helper requests, camera veto and object finding rules (10.4). Corrected `/act`: a blocked forward step becomes `done`, not a turn |

## 1. Scope

Defines every electrical and data interface of ROVER1: power, the controller's signal pins, the Bluetooth LE
link, the line protocol carried over Bluetooth and USB, and the HTTP interfaces between the phone page and the
helper on the Raspberry Pi. It is the reference for anyone writing a new client, replacing a module or
verifying the system.

**Status keys** used in the tables: **V** = verified on the rover, **A** = assumed from the kit design, not measured.

## 2. Applicable documents

| ID | Document | Use |
|---|---|---|
| AD1 | ELEGOO Smart Robot Car Kit V3.0 Plus manual and shield documentation (from ELEGOO) | Wiring and module data |
| AD2 | `docs/ROVER1-Wiring-Schematic.md`, `kicad/robo-car-reference/` | Pin map and interconnect schematic |
| AD3 | `docs/ROVER1-User-Guide.md` | Operator procedures |
| AD4 | `docs/ROVER1-Systems-Engineering-Notes.md` | Requirements verification matrix (R1 to R14) and test records (T1 to T10) |
| AD5 | `ROVER1-Changelog.md` | Release contents and part versions |
| AD6 | Bluetooth Core Specification (GATT), W3C Web Bluetooth | BLE behaviour of the link |

## 3. System overview

| Unit | Part | Role |
|---|---|---|
| Controller | ELEGOO UNO R3 (ATmega328P SMD, 16 MHz, 32 KB flash, 2 KB RAM, 1 KB EEPROM; Holtek HT42B534 USB-serial) | Runs the firmware. Arduino UNO footprint, different circuit |
| Shield | ELEGOO Smart Car Shield V3.0 Plus | Connectors for all modules |
| Motor driver | L298N dual H-bridge | Left and right motor pairs |
| Drive | 4 × DC gear motor 1:48 | Skid steering, motors paired per side |
| Ranging | HC-SR04 ultrasonic on an SG90 servo | Scanning distance sensor |
| Downward sensing | 3-channel IR line tracker | Reserved for an edge guard |
| Radio | BT16 Bluetooth LE module | Operator link |
| Power | 2S Li-ion pack, 7.4 V nominal (8.4 V full), 4000 mAh | All power |
| Camera (optional) | Old Android phone riding on the rover, running `web/eye.html` in Chrome (reference: LG Nexus 5, Android 6.0.1, Chrome 44) | Sends pictures over Wi-Fi to the helper. Advisory: it can veto a planned forward step, never drive. Own battery, no wiring to the rover |

### 3.1 Interface register

| ID | Interface | Between | Section |
|---|---|---|---|
| IF-P | Power distribution | Battery, shield, controller, modules | 4 |
| IF-S | Controller signal pins | Controller and modules | 5 |
| IF-B | Bluetooth LE link | Rover and one client (phone or laptop) | 6 |
| IF-L | Line protocol (UART) | Firmware and client, over IF-B or USB | 7 |
| IF-H | HTTP helper API | Phone page and helper on the Pi | 10 |
| IF-M | Model API | Helper and Ollama on a local computer | 10 |
| IF-C | Camera page API (HTTP) | Camera phone and helper on the Pi | 10.1 |
| IF-V | Object detector API (HTTP) | Helper and a detector service on a local computer | 10.3 |

![ROVER1 system block diagram](images/ROVER1-System-Block-Diagram.svg)

## 4. Power interfaces (IF-P)

| ID | Interface | Voltage | Notes | Status |
|---|---|---|---|---|
| P1 | Battery pack output | 7.4 V nominal, 8.4 V full | Pack switch → shield POWER_IN → diode D1 → Vin rail | V |
| P2 | Pack charging input | 5 V micro-USB | On the battery box; charging only | V |
| P3 | L298N motor supply | Battery minus diode drop | Shield Vin rail; USB alone does not drive the motors | V |
| P4 | 5 V logic rail | 5 V | UNO regulator (from Vin); feeds servo, HC-SR04, BLE, line tracker | V |
| P5 | UNO USB-B | 5 V from host | Logic, servo and sensors only, not motors | V |

Run time per the kit: about 2 hours.

## 5. Signal interfaces (IF-S, UNO pins)

| ID | Pin | Name | Dir | Electrical | Behaviour | Status |
|---|---|---|---|---|---|---|
| S1 | D5 | ENA (left speed) | Out | 5 V PWM, Timer0, ~980 Hz | Duty 0–255; motors stall below about 40–90 | V |
| S2 | D7 | IN1 (left) | Out | 5 V digital | Forward: IN1 HIGH, IN2 LOW | V |
| S3 | D8 | IN2 (left) | Out | 5 V digital | | V |
| S4 | D6 | ENB (right speed) | Out | 5 V PWM, Timer0 | Duty 0–255 | V |
| S5 | D9 | IN3 (right) | Out | 5 V digital | Forward: IN3 LOW, IN4 HIGH (reversed wiring) | V |
| S6 | D11 | IN4 (right) | Out | 5 V digital | | V |
| S7 | D3 | Servo | Out | 5 V servo pulse, Timer1 | 90° = straight ahead; lower angle = right | V |
| S8 | A5 | US TRIG | Out | 5 V digital | 10 µs pulse per ping | V |
| S9 | A4 | US ECHO | In | 5 V digital | cm = echo µs / 58; timeout 20 ms (~3.4 m) | V |
| S10 | D0 | UART RX | In | 5 V TTL, 9600 8N1 | From BLE module TX and the USB chip | V |
| S11 | D1 | UART TX | Out | 5 V TTL, 9600 8N1 | To BLE module RX and the USB chip | V |
| S12 | D2 / D4 / D10 | Line L / M / R | In | 5 V digital | HIGH = no reflection | V (reads), A (polarity) |
| S13 | D12 | IR receiver | In | 5 V, active low | Unused: servo noise corrupts it | V |
| S14 | D13 | LED | Out | 5 V | Blinks during the autostart countdown | V |
| S15 | A0–A3 | Spare | – | 5 V analog or digital | Reserved for obstacle sensors and bumpers | – |

**Constraints**
- S10/S11 are shared by USB and the BLE module: remove the module for firmware uploads.
- There is no hardware link-loss signal from the BLE module; the firmware uses a software watchdog (section 8).

## 6. Bluetooth LE interface (IF-B)

| Item | Value | Status |
|---|---|---|
| Advertised name | `ELEGOO BT16` | V |
| Service | `0000ffe0-0000-1000-8000-00805f9b34fb` | V |
| Rover → client | Characteristic `ffe1`, notify | V |
| Client → rover | Characteristic `ffe2`, write without response | V |
| Payload | ASCII, forwarded to and from the UNO UART at 9600 baud | V |
| Packet size | ≤ 20 bytes per write, ~20 ms apart; clients serialise writes | V |
| Connections | One client at a time | V |
| Range | ~10 m line of sight, less through walls | A (typical BLE) |

## 7. Line protocol (IF-L)

### 7.1 Framing

- 9600 baud, 8N1, over UART (USB) or BLE.
- A command ends with `\n`, `\r` or `;`. Several commands per line are allowed (`speed 120; stop 30`).
- Case-insensitive. Up to 39 characters per command; longer input is truncated.
- Name and value are separated by a space or `=`.
- Replies and unsolicited messages are single lines ending in `\r\n`.

### 7.2 Commands (client → rover)

| Command | Effect | Reply |
|---|---|---|
| `go`, `g`, `explore` | Enter EXPLORE | `MODE EXPLORE` |
| `follow` | Enter FOLLOW | `MODE FOLLOW` |
| `pause`, `p` | Stop motors, centre the sensor, PAUSED | `MODE PAUSED` |
| `diag` | Board health report | `DIAG ...` line (see below) |
| `reset` | Stop the motors and restart the chip; settings are kept | `OK resetting`, then the start-up lines |
| `fwd` / `back` | One drive step of `move` ms (enters MANUAL) | `OK step forward` / `OK step back`, or `REFUSED forward: too close` / `REFUSED forward: edge` |
| `left` / `right` | One spin step of `turnms` ms (right adds `turnbias`) | `OK step left` / `OK step right` |
| `faster` / `slower` | `speed` ± 10, saved | `OK speed = N` |
| `scan` | Stop, sweep the sensor once | `SCAN` line (7.4), then a status line with `last: scan done` |
| `status`, `s` | One status line | Status line (7.3) |
| `watch` / `watch off` | Status stream on / off | `OK watch on` / `OK watch off` |
| `hb` | Heartbeat: refreshes the watchdog | None |
| `version` | Firmware release | `FW 1.0.0` |
| `show` | List all settings | One `name=value` line each |
| `<setting>` | Read one setting | `name = value` |
| `<setting> <n>` | Set and save, clamped to range | `OK name = value` |
| `defaults` | Restore default settings | `OK settings back to defaults` |
| `help` | Command summary | One line |

### 7.3 Status line (rover → client)

```
<MODE> left=<cm> ahead=<cm> right=<cm> floor=<L><M><R> pwm=<L>,<R> speed=<n> last: <event>
```

`last:` is always the final field; clients split on it.

### 7.4 Scan line (rover → client)

```
SCAN <angle>:<cm> <angle>:<cm> ...
```
One pair per sweep angle, from `sweepmin` to `sweepmax` in `sweepstep` steps (default 30° to 150°, 21 angles).

### 7.5 Data dictionary

| Field | Message | Type | Units | Range | Meaning |
|---|---|---|---|---|---|
| MODE | Status, `MODE` | Enum | – | `EXPLORE`, `FOLLOW`, `MANUAL`, `PAUSED` | Current mode |
| left / right | Status | Integer | cm | 2–300 | Closest return at sweep angles above 100° (left) / below 80° (right); 300 = nothing in range |
| ahead | Status | Integer | cm | 2–300 | Forward distance to the nearest return inside the rover's path (`width` cm either side), from any angle; 300 = clear |
| floor | Status | 3 bits | – | `000`–`111` | Line tracker L, M, R raw reads |
| pwm L, R | Status | Integer | duty | −255 to 255 | Last commanded wheel speeds, before trim; negative = reverse |
| speed | Status | Integer | duty | 60–255 | Current `speed` setting |
| event | Status (`last:`) | Text | – | See 7.6 | Last thing the rover did or decided |
| angle | Scan | Integer | degrees | 0–180 | Sensor direction; 90 = ahead, lower = right |
| cm | Scan | Integer | cm | 2–340; 300 = none | Closest of two pings at that angle |
| version | `FW` | Text | – | semantic version | Firmware release |

### 7.6 Events and unsolicited messages

Events (`last:`): `starting`, `cruising`, `following`, `looking for you`, `manual`, `step done`, `scan done`,
`paused by command`, `too close, won't drive forward`, `edge, won't drive forward`, `edge, not following`,
`link lost, stopped`.

Unsolicited lines: `FW <version>` and `RESET <cause>` at start-up; `DIAG ...` every 2 s while the status stream is on; `REFUSED forward: <reason>` when a step is refused mid-way; `MODE <name>` on every mode change; `Blocked`, `Stuck`,
`Edge! (no floor ahead)` when the explorer starts an escape; `Link lost, stopped`.

### 7.7 Error handling

| Condition | Rover response | Client expectation |
|---|---|---|
| Unknown command | `? unknown: <word>  (type help)` | Show it; do not retry automatically |
| Value outside range | Clamped; reply shows the stored value | Read back the reply |
| Command over 39 characters | Truncated | Keep commands short |
| Forward step with an obstacle under 15 cm (before or during the step) | Motors stop, step ends, `REFUSED forward: too close`, `last: too close, won't drive forward` | Treat as a safety refusal, not a fault; do not count the step as driven |
| No message for `watchdog` s while moving | Stops (PAUSED), `Link lost, stopped` | Send `hb` every 1 s |
| Second client connects | Refused by the BLE module (one client) | Disconnect the other client first |

### 7.8 Settings (EEPROM, survive power-off)

| Name | Default | Range | Meaning |
|---|---|---|---|
| speed | 130 | 60–255 | Top speed (PWM duty) |
| minspeed | 90 | 60–255 | Slowest creep near obstacles |
| slow | 100 | 20–200 | cm: start slowing when something is this close ahead |
| steer | 60 | 10–150 | cm: curve away from side objects this close |
| stop | 32 | 8–100 | cm: stop, back up and turn (EXPLORE) |
| clear | 55 | 20–200 | cm: stop spinning once this much space ahead |
| gain | 20 | 0–100 | Curve strength × 10 |
| turn | 180 | 80–255 | Spin-in-place speed |
| backup | 300 | 0–2000 | ms reversing before a turn |
| sweepmin / sweepmax | 30 / 150 | 0–90 / 90–180 | Sweep edges (degrees) |
| sweepstep | 6 | 3–30 | Degrees per sweep step (max 25 angles) |
| stepms | 30 | 20–300 | ms per sweep step while exploring |
| width | 20 | 5–50 | cm: half the rover's width plus margin ("in my path") |
| stuck | 2000 | 500–10000 | ms of unchanged readings = stuck |
| follow | 30 | 15–80 | cm kept from the target in FOLLOW |
| edge | 0 | 0–1 | Edge guard (off: polarity not floor-tested) |
| autostart | 0 | 0–1 | 1 = start exploring 5 s after power-on |
| move | 600 | 100–3000 | ms per forward/back step |
| turnms | 395 | 50–2000 | ms per left/right step; about 45° on this rover |
| trim | 15 | −30 to 30 | % power taken off one side; + weakens the right side |
| turnbias | 35 | −300 to 300 | ms added to right steps so they match left steps |
| watchdog | 3 | 0–30 | s of silence before the rover stops itself; 0 = off. Armed after the first byte |

A change to the settings layout requires a new `MAGIC` value, which resets settings to these defaults on the first boot.


**Board health line (firmware 1.2.0)**

`DIAG temp=<C> vcc=<mV> loop=<Hz> ram=<bytes> up=<s> clock=<MHz> reset: <cause>`

| Field | Units | Meaning |
|---|---|---|
| temp | °C | Chip's built-in sensor, uncalibrated (about ±10 °C); for trends only. Each report takes about 45 ms (reference settling) |
| vcc | mV | 5 V rail measured against the 1.1 V internal reference (not the battery) |
| loop | Hz | Main loop passes per second over the last 2 s |
| ram | bytes | Free memory between the heap and the stack (2048 total) |
| up | s | Time since the last reset |
| clock | MHz | CPU clock (16, fixed crystal) |
| reset | text | `reset command`, `watchdog (code stopped responding)`, `brown-out (supply dipped)`, `power-on`, or `power-on or reset button` when the boot code has cleared the flags |

**Hardware watchdog (firmware 1.2.0):** 1 s timeout, fed by the main loop and every wait. First timeout: an
interrupt sets both motor enables to 0. Second timeout (1 s later): chip reset, reported as
`watchdog (code stopped responding)`.
## 8. Timing

| Item | Value | Source |
|---|---|---|
| Status stream (`watch` on) | Every 250 ms | Firmware |
| Client heartbeat (`hb`) | Every 1 s | Phone page, `robo` interactive, `tools/robo_seq.py` |
| Link-loss timeout | `watchdog` s (default 3) | Firmware |
| Forward / back step | `move` ms (default 600) | Firmware |
| Left / right step | `turnms` / `turnms + turnbias` ms (395 / 430) | Firmware |
| Scan sweep | ~2.3 s for 21 angles (350 ms settle, then 60 ms per angle, 2 pings each) | Measured |
| Sweep step while exploring | `stepms` ms per angle (default 30) | Firmware |
| Escape spin | Up to 2.5 s | Firmware |
| Plan step spacing (page) | Step time + 350 ms | Phone page |
| Helper response (`/ask`, `/act`) | ~2 s typical (model dependent) | Measured with gemma4 |
| Optional comms delay | `delayMs` each way, per page version | `web/missions.json` |

## 9. Mode behaviour

| Mode | Sensor | Motion |
|---|---|---|
| PAUSED | Centred, still | Motors off. Power-on default |
| EXPLORE | Sweeps `sweepmin`–`sweepmax` in `sweepstep`° steps | Speed scales from `minspeed` (at `stop`) to `speed` (at `slow`); curves away from sides; escape: stop, reverse `backup` ms, look left and right, spin toward the open side until 3 readings exceed `clear` (max 2.5 s) |
| FOLLOW | Scans 70–110° in 10° steps | Locks on the nearest return within 120 cm, holds `follow` cm (±5 cm), turns to face it; "looking for you" when nothing is within 120 cm |
| MANUAL | Centred | One timed step per command, then stops |

Stuck detection (EXPLORE): every `stuck` ms the readings are compared with a snapshot. Stuck when at most one
angle changed by 5 cm or more while at least three angles see something, or when no angle hears any echo.

## 10. Software interfaces (IF-H, IF-C, IF-M, IF-V)

| Component | Location | Interface |
|---|---|---|
| Firmware | `sketches/robo_car/robo_car.ino` | IF-L |
| Phone page | `web/index.html`, `web/garden_art.js`, `web/missions.json` | IF-B (Web Bluetooth), IF-H |
| Camera page | `web/eye.html` (ES5 JavaScript, for Chrome 44) | IF-C |
| Page server and helper | `pi/serve_nocache.py`, `pi/robo_llm.py`; `pi/robocar-web.service` | HTTP :8088, home network only |
| Object detector (optional) | Separate service on the model computer, not in this repository (10.3) | IF-V |
| Laptop tools | `robo.py`, `tools/robo_seq.py` | IF-B (bleak) or USB |

### 10.1 HTTP helper API (IF-H, IF-C)

| Request | Body | Response |
|---|---|---|
| `GET /ask/health` | – | `{"ok": bool, "model": text, "version": text}` |
| `POST /ask` | `{"text": text}`, ≤ 2000 bytes | `{"commands": [text], "reply": text, "ms": int}`; commands are whitelisted IF-L commands plus `wait N` |
| `POST /act` | `{"goal": text, "scan": {angle: cm}, "in_path": int, "history": [text, ≤ 10]}`, ≤ 4000 bytes | `{"action": "fwd"\|"back"\|"left"\|"right"\|"done", "why": text, "obs": object, "camera": [object] or "off", "ms": int}`, plus `"found": label` or `"veto": true` when those apply (10.4). `fwd` becomes `done` when `in_path` ≤ 25 cm |
| `POST /see` (IF-C) | `{"image": JPEG base64, optional data: prefix, optional "live": bool}`, ≤ 1.5 MB | `{"ahead": text, "clear": bool, "suggest": "fwd"\|"left"\|"right"\|"back"\|"none", "why": text, "ms": int, "objects": [{"label", "conf", "box": [x1, y1, x2, y2] as 0–1 of the picture, optional "mask" (10.3)}], "yolo_ms": int or null}`. `suggest` is never `fwd` when `clear` is false. The detector answers at once (about 0.3 s); `ahead`, `clear`, `suggest` and `why` come from the model, which runs in the background at most every 3 s and is used only while its picture is under 5 s old (otherwise `clear` is null) |
| `POST /frame` (IF-C) | `{"image": "data:image/jpeg;base64,…"}` | `{"ok": bool}`. Newest frame for the Cam view, kept in memory only and replaced by the next |
| `GET /frame/latest` | – | `{"image": text or null, "age_ms": int or null, "see": last /see answer with its time "t" (HH:MM:SS.mmm) and "live" (the Eye's Live rate)}` |
| `GET /frame/analysed` | – | `{"image": text or null, "see": last /see answer}`: the exact picture that answer came from (memory only), so its boxes can be drawn where they belong |
| `GET /camera/veto` | – | `{"veto": bool, "why": text, "age_ms": int or null}` (10.4) |
| `GET /missions.json` | – | Page versions: name, scenery, optional `delayMs` |

An empty `/ask` text returns HTTP 400 with a prompt to type something. Every other failure (model down, bad model
output) returns HTTP 200 with an empty plan or `"action": "done"` and a plain-English reason, so the page always
has something safe to show.

### 10.2 Model API (IF-M)

The helper calls Ollama's chat API (`ROBO_OLLAMA_URL`, default `http://localhost:11434/api/chat`) with model
`ROBO_MODEL` (default `gemma4:latest`), set in `pi/robocar.env` on the Pi. The model's output is advisory: it is
parsed, checked against the whitelist and clamped before anything reaches the phone. For `/see` the picture is
sent with the request, together with the detector's list of objects.

### 10.3 Object detector API (IF-V, optional)

Set `ROBO_YOLO_URL` in `pi/robocar.env` (for example `http://<model-computer>:8091/detect`); unset means no
detector, and the camera answers come from the model alone.

| Request | Body | Response |
|---|---|---|
| `POST /detect` | `{"image": JPEG base64}` | `{"objects": [{"label": text, "conf": 0–1, "box": [x1, y1, x2, y2] as 0–1, optional "mask": [[x, y], …] as 0–1}], "ms": int}`; on failure `{"objects": [], "error": text}` |
| `GET /health` | – | `{"ok": true, "model": text}` |

`mask` is the object's outline from a segmentation model (for example YOLO11m-seg), at most 80 points; a plain
detector leaves it out. The helper clamps it and passes it through `/see` for drawing only: driving and the veto use
the box alone.

The helper waits at most 3 s and treats any failure as "no objects". It drops labels that cannot be indoors and
that the rover's own chassis triggers (`IGNORE_LABELS` in `pi/robo_llm.py`). Any service returning this JSON
works. The reference set-up runs Ultralytics YOLO26 medium at 640 px with a 45% confidence cut-off on the model
computer; it is kept out of this repository because Ultralytics is licensed AGPL-3.0 (set-up in the build
environment document).

### 10.4 Camera rules (veto and finding)

| Rule | Value | Behaviour |
|---|---|---|
| Fresh answer | ≤ 8 s old | Older or missing camera answers are ignored: no veto, no finding |
| Veto | An object at ≥ 60% confidence whose box centre is within 0.3–0.7 of the width and whose bottom is below 0.65 of the height; boxes ≥ 0.85 of the width (floor surfaces) and the Goal's own target are skipped. The model's `clear: false` vetoes only when the detector names nothing ahead (centre in the band, a box covering the centre line, or the goal's target anywhere in view) | A forward step in Plan mode is not sent and the plan stops; in Goal mode `fwd` becomes `done` with the reason. Never steers. Manual buttons and STOP are not affected |
| Fails open | – | No fresh answer = no veto. The firmware's 15 cm refusal and the helper's 25 cm block remain the primary protection |
| Goal waits for a new picture | ≤ 7 s | Each `/act` waits for a camera answer that arrived after the request, so no step is chosen from a picture taken before the last move |
| Search | Target not in view | The helper turns the whole rover left, about 45° per step, up to 8 steps (one full circle, once per goal and again only after the target is lost). Then it roams: forward while the sensor reads 60 cm or more, the camera checking every step; at an obstacle, or a camera veto, it turns toward the more open side instead of stopping. No fresh camera picture within 7 s stops a find. The camera is fixed to the chassis, not on the sensor servo, so the sensor sweep does not move it (systems engineering notes, section 6) |
| Steering | Target in view | Ahead = box centre in the middle band, or a box that covers the picture's centre line (a close, wide target). Off to one side: turn toward it; a half turn (`"small": true`, the page stops the turn at about 45% of `turnms`, about 20°) when the box centre is within 0.2–0.8, because a full 45° turn is most of the camera's view and would swing the target to the other side. Straight ahead with more than 40 cm clear: forward. Decided by the helper; the model is not asked during a find |
| Target | Detector label or common word in the goal ("find me" = person, "sofa" = couch) | The model gets each object's label, side (left under 0.35 of the width, right over 0.65, otherwise ahead) and size (box height, 0–1) |
| Hand-over | Target seen straight ahead in the last 20 s, now out of view | The camera loses objects up close (systems engineering notes, camera measurements), so the helper drives `fwd` on the sensor alone; the 25 cm block and the firmware still apply |
| Found | Target straight ahead (seen now, or in hand-over) and `in_path` ≤ 45 cm | Decided by the helper, not the model: returns `done` with `"found"`. Box size is not used: tall objects fill the picture from about 3 ft |

## 11. Verification matrix

Methods: **T** test, **I** inspection, **A** analysis, **D** demonstration. Test IDs and their results are in AD4
(systems engineering notes, section 5); requirement-level status is in its requirements matrix.

| Item | Method | Evidence | Status |
|---|---|---|---|
| IF-P power paths (P1–P5) | I, D | ELEGOO schematic; motors run only with the pack on | Verified |
| IF-S pin map (S1–S14) | T | Motor, servo, sensor and line-tracker tests at bring-up | Verified (S12 polarity open) |
| IF-B service, characteristics, one client | T | Phone and laptop clients; second client refused | Verified |
| IF-L commands and replies (7.2) | T | Command-by-command checks over USB and BLE | Verified |
| Status line and data dictionary (7.3, 7.5) | T | Parsed by the page; T7 | Verified |
| Forward refusal under 15 cm (7.7) | T | T3 | Verified |
| Watchdog stop (7.7, 8) | T | T4 | Verified |
| Turn and step timing (8) | T | T2, T5 | Verified |
| HTTP helper API (10.1) | T | Health and plan requests from the page and command line | Verified |
| Whitelist and clamping (10.1, 10.2) | I, T | Code inspection of `pi/robo_llm.py`; T6 | Verified |
| Camera page and detector APIs (10.1, 10.3) | T | Sample picture through `/see`; camera phone on the rover, hundreds of pictures | Verified |
| Camera veto (10.4) | T | T9 | Verified on the helper; not yet seen stopping a real plan run |
| Finding an object (10.4) | T | T10 | Not yet run on the rover |

## 12. Open items

Tracked in `ROVER1-Issues-Log.md` (open table). Interface-related ones: line tracker polarity before enabling
`edge` (ISS-O4), Bluetooth range (ISS-O5), reset cause after upload (ISS-O7), camera veto and finding on the rover
(ISS-O8, ISS-O9), detector service start-up (ISS-O10).

## Appendix A. Planning constants

Values the page and the helper use, derived from the measurements in AD4 (section 5):

| Constant | Value | Used for |
|---|---|---|
| Ground speed for planning | 36 cm/s (±20%) at `speed` 130 | Turning distances into timed steps (helper) |
| Spin-up loss | About 4 cm per step | Added to each timed step (helper) |
| Turn per step | About 45° at `turnms` 395 | Turning angles into steps (helper) |
| Wheel speed from motor power | (\|pwm\| − 40) × 0.4 cm/s per side | Estimated motion on the page (no encoders, so it drifts) |
