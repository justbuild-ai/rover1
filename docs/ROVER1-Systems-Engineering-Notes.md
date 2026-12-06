# ROVER1 systems engineering notes

How the rover was scoped, designed, traded and verified. Written as a learning record: what was decided, why,
and what the tests showed. Version 1.0, 2026-12-05.

## 1. Purpose and constraints

**Purpose:** a test bed for letting a language model command a physical system safely, as a step toward
vision-language-action (VLA) command and control.

**Constraints**
- No additional spending: use the kit and the computers already on hand.
- The model is never trusted alone; anything it proposes passes through deterministic checks.
- Everything runs locally (no cloud model, no internet dependency during operation).
- One step at a time: each change is tested on the rover before the next.

## 2. Requirements

| ID | Requirement | Verified by |
|---|---|---|
| R1 | The rover shall refuse to drive forward into an obstacle closer than 15 cm, regardless of the command source | Test T3 |
| R2 | The rover shall stop by itself within 3 s if it hears nothing from the operator while moving | Test T4 |
| R3 | Only whitelisted commands with values inside firmware ranges shall reach the rover from the model | Inspection of `pi/robo_llm.py`, test T6 |
| R4 | The operator shall be able to stop the rover at any time with one control | Test T1 |
| R5 | Plain-English requests shall be turned into a visible plan before anything runs | Test T6 |
| R6 | The operator display shall show what the sensor sees, in near real time | Test T7 |
| R7 | The display shall show estimated motion in every mode, and label it as an estimate | Test T8 |
| R8 | Distance and turn commands shall be calibrated against measurements | Tests T2, T5 |
| R9 | All interfaces shall be documented so another person can rebuild and operate the system | `docs/ROVER1-EICD.md` review |

## 3. Architecture

```
 Operator (phone page, Web Bluetooth)
   │  BLE, 20-byte packets, line protocol
   ▼
 Rover firmware (Arduino UNO)        reflexes · link watchdog · sensor sweep · settings in EEPROM
   ▲
   │  phone relays the approved plan
 Guard (Raspberry Pi, HTTP on the home network)   whitelist · value clamps · forward block at 25 cm
   ▲
 Planner (offline LLM via Ollama)                 proposes plans or one next step; advisory only
```

**Runtime assurance (simplex pattern):** the planner is the untrusted, capable layer; the guard and the
firmware are simple, deterministic and always in the loop. The innermost check (15 cm forward refusal) runs on
the rover itself, so it still acts during a delayed or lost link.

**Degraded modes**
- Link lost: the firmware watchdog stops the rover after 3 s of silence.
- Model unavailable: the guard returns "stop" and the operator uses the buttons.
- Phone Wi-Fi blip during the autonomous loop: up to 3 retries, then stop.

## 4. Trade studies

| Decision | Options considered | Choice and reason |
|---|---|---|
| Operator link | Telegram bot through a server, Mac command line, phone Web Bluetooth | Phone Web Bluetooth: no server in the control path, lowest latency, works offline. Telegram version built, then retired |
| Where the model runs | Cloud API, local Mac | Local (Ollama, Gemma): no cost, no internet dependency, about 2 s per request |
| Position estimate | Wheel encoders, IMU, dead reckoning from commands | Dead reckoning from reported wheel speeds: no purchase needed; drift accepted and labelled |
| Firmware updates over the air | Bluetooth upload, USB | USB only: the module has no reset line, its baud rate differs from the bootloader's, and BLE timing is too loose. A small on-board computer would solve it later |
| Straight-line driving | Encoders with closed-loop control, software trim | Software trim (15%): free, good enough for open-loop motors |

## 5. Verification

Tests run on the rover on 2026-12-05 (tiles and carpet, indoor).

| Test | What was checked | Result |
|---|---|---|
| T1 | Pause command during Explore and Follow (sent from a laptop over Bluetooth) | Pass: stopped on command |
| T2 | Speed against a tape measure at three speed settings | 130 ≈ 1.6 ft/s, 200 ≈ 1.9 ft/s, 255 ≈ 2.7 ft/s; planning value 36 cm/s |
| T3 | Forward refusal toward a door | Pass on firmware 1.0.1: at 10 cm, forward steps refused immediately (`REFUSED forward: too close`), backing away still allowed. On 1.0.0 the rover also stopped (12–14 cm, never touched) but reported "step done" |
| T4 | Link-loss watchdog: start Explore, then send nothing | Pass: stopped after about 3 s, reported "link lost" |
| T5 | Turn calibration with the sensor (wall-band method) | 45° per step; 4 left + 4 right returned within 9° |
| T6 | Plain-English plans ("turn around", "drive 10 feet and do a 360") | Pass after adding deterministic expansion of distances and angles |
| T7 | Sensor accuracy and aim against a wall at 26 in (66 cm) | Reads 65–66 cm; aim within 3° after correcting the mount |
| T8 | Estimated motion in Explore and Follow on the display | Pass: rover and scene move with the real rover |

**Defects found by testing, and fixed**
- The watchdog could trigger falsely: a timestamp could land 1 ms in the future and the subtraction wrapped.
- A heartbeat arriving during a slow command was glued onto it (`scanhb`), so the command was rejected.
- The status stream is a toggle; a second client connecting switched it off, freezing the display.
- The sensor mount was 13° off after it came loose; found by the wall test, fixed mechanically.
- A forward refusal was overwritten by "step done" when the step's time ran out, so operator, page and model were told the step succeeded. Found by T3; fixed in firmware 1.0.1 (refuse before moving, end the step, report `REFUSED`).

## 6. Known limits and risks

| Limit | Effect | Mitigation now | Later |
|---|---|---|---|
| Open-loop motors | Distances ±20%, position drift | Calibration; estimate labelled as such | Encoders or visual odometry |
| Ultrasonic sensor | Misses thin or low objects | Forward refusal, slow speeds | Camera, bumpers |
| Bluetooth range ~10 m, one client | Operator must stay close | Watchdog stops the rover on loss | On-board computer with Wi-Fi |
| Model errors | Wrong or unsafe plans | Whitelist, clamps, firmware reflexes, visible plan | Evaluation set of requests |

## 7. Lessons learned

- State limits (range, accuracy, drift) before building, not after.
- Keep the safety-critical checks small and on the vehicle; let the clever parts be optional.
- A test that measures against something known (a wall, a tape) finds problems that watching does not.
- Every firmware change gets a smoke test before and after upload; two defects above came from one change.

## 8. Next

1. On-board camera (vision) and on-device inference.
2. Vision-language-action experiments inside the same guard and reflex layers.
3. Formal interface document upgrades: document control, data dictionary, verification matrix.

---
Sorin Puscau, with Claude (Anthropic) as an AI pair engineer.
