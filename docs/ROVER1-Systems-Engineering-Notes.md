# ROVER1 systems engineering notes

How the rover was scoped, designed, traded and verified. Written as a learning record: what was decided, why,
and what the tests showed. Applies to the release in `ROVER1-Changelog.md`; updated 2026-12-05.

## 1. Purpose and constraints

**Purpose:** a test bed for letting a language model command a physical system safely, as a step toward
vision-language-action (VLA) command and control.

**Constraints**
- No additional spending: use the kit and the computers already on hand.
- The model is never trusted alone; anything it proposes passes through deterministic checks.
- Everything runs locally (no cloud model, no internet dependency during operation).
- One step at a time: each change is tested on the rover before the next.

## 2. Requirements verification matrix (RVM)

Methods: **I** inspection, **A** analysis, **D** demonstration, **T** test. Test IDs refer to section 5.
Baseline: Body 1.2.1, Console 1.7.0, Brain 1.7.0, Eye 0.7.0.

| ID | Requirement | Rationale | Method | Verification event | Success criteria | Result | Status |
|---|---|---|---|---|---|---|---|
| R1 | The rover shall refuse to drive forward when an obstacle is closer than 15 cm, regardless of the command source | Last line of defence that does not depend on the link or the model | T | T3 | No forward motion inside 15 cm; refusal reported | Refused at 10 cm from a door, `REFUSED forward: too close` | Verified |
| R2 | The rover shall stop by itself within 3 s when it hears nothing from the operator while moving | No hardware link-loss signal; a lost or delayed link must not leave it driving | T | T4 | Stops ≤ 3 s after the last message; reports link lost | Stopped after ~3 s, `Link lost, stopped` (Body 1.0.0 and 1.0.1) | Verified |
| R3 | Only whitelisted commands with values inside firmware ranges shall reach the rover from the model | The model is untrusted | I, T | Code inspection of `pi/robo_llm.py`; T6 | Unknown commands rejected; values clamped | Unknown words rejected with a message; settings clamped | Verified |
| R4 | The operator shall be able to stop the rover at any time with one control | Basic operator authority | T | T1 | Motion stops on one command in every mode | Pause stopped Explore and Follow (sent from a laptop). Phone STOP button used routinely, not separately recorded | Verified (laptop); phone button to record |
| R5 | Plain-English requests shall be shown as a plan before anything runs | Operator stays in the loop | D, T | T6; page demonstration | Plan visible as steps; runs only on the operator's action or an explicit auto-run setting | Plans shown as tags; Run / Cancel; auto-run off by default | Verified |
| R6 | The operator display shall show what the sensor sees in near real time | Situational awareness | T, D | T7; status stream at 4 Hz on the page | Readings within a few cm of a known target; display updates while driving | 65–66 cm read at 66 cm; radar dots and pins update in Explore | Verified |
| R7 | The display shall show estimated motion in every mode and label it as an estimate | Honest display of an open-loop system | D | T8 | Rover and scene move with the real rover; label says estimate | Moves in Manual, Explore, Follow; label "Estimated from wheel speeds (drifts over time)" | Verified |
| R8 | Distance and turn commands shall be calibrated against measurements | Plans in centimetres and degrees must mean something | T | T2, T5 | Distance within ±20%; 45° steps return near the start after 4 + 4 | 36 cm/s planning value (±20%); 4 left + 4 right within 9° | Verified |
| R9 | Every refused or failed command shall be reported to the operator as such | Operator, page and model must not believe a refused step happened | T | T3 retest on Body 1.0.1 | Refusal appears as `REFUSED`, not `step done` | Reported correctly on 1.0.1 (failed on 1.0.0, fixed) | Verified |
| R10 | Each part shall report its version | Field issues must be traceable to a build | D | Page footer after connecting | Console, Body and Brain versions visible | "Page 1.0.x, Rover firmware 1.0.x, Helper 1.0.0" (before the 2026-12-08 rename) | Verified |
| R11 | All interfaces shall be documented so another person can rebuild and operate the system | Hand-over and review | I | Review of `docs/ROVER1-EICD.md` rev C, wiring, build environment | Every interface in the register defined with formats, ranges, timing and errors | Documents complete; owner review pending | Pending sign-off |
| R12 | If the rover's code stops responding, the motors shall stop within 2 s without operator action | The link-loss stop runs in the same code and would freeze with it | I, T | Code inspection of the watchdog; reset test on Body 1.2.0 | Motors off on the first timeout; chip restarts; upload still works afterwards | Watchdog reset, restart and re-upload verified; forced-freeze test not yet run | Partially verified |
| R13 | When a fresh camera answer reports the path blocked, a planned or Goal-mode forward step shall not run | The ultrasonic beam misses some obstacles; the camera adds an independent check that can only stop | T | T9 | Forward step vetoed with a blocking picture; no veto when the answer is stale | Vetoed from a test picture the model called clear; live chair veto in Goal mode; no veto when stale | Verified on the helper; real plan run pending (ISS-O9) |
| R14 | In Goal mode, the rover shall find an object named in the goal when the camera can recognise it, and stop when it is centred and close | First vision-guided behaviour, still inside the same safety layers | T | T10 | Turns toward the target, approaches, stops with "found" | Not yet run on the rover | Not verified (ISS-O8) |

## 3. Architecture

![ROVER1 system block diagram](images/ROVER1-System-Block-Diagram.svg)

The same system as safety layers, from the operator inward:

```
 Operator (phone page, Web Bluetooth)
   │  BLE, 20-byte packets, line protocol
   ▼
 Rover firmware (Arduino UNO)        reflexes · link watchdog · sensor sweep · settings in EEPROM
   ▲
   │  phone relays the approved plan
 Guard (Raspberry Pi, HTTP on the home network)   whitelist · value clamps · forward block at 25 cm · camera veto
   ▲                        ▲
 Planner (offline LLM)     Camera (old phone) + object detector + model    advisory; can only veto a forward step
```

**Runtime assurance (simplex pattern):** the planner is the untrusted, capable layer; the guard and the
firmware are simple, deterministic and always in the loop. The innermost check (15 cm forward refusal) runs on
the rover itself, so it still acts during a delayed or lost link.

**Camera (optional).** An old phone on the rover sends a picture every 2 to 8 s. The detector names objects and
the model describes the way ahead (rules in the EICD, section 10.4). The camera has two powers only: it can veto a
planned forward step, and in Goal mode it tells the planner where a named object is. It never sends commands to
the rover. It fails open: a missing or stale camera answer removes the veto rather than stopping everything,
because the camera phone is optional and the sensor and firmware checks already protect the rover.

**Degraded modes**
- Link lost: the firmware watchdog stops the rover after 3 s of silence.
- Model unavailable: the guard returns "stop" and the operator uses the buttons.
- Phone Wi-Fi blip during the autonomous loop: up to 3 retries, then stop.
- Camera off, stale or detector down: no veto and no finding; everything else works as before.

## 4. Trade studies

| Decision | Options considered | Choice and reason |
|---|---|---|
| Operator link | Telegram bot through a server, Mac command line, phone Web Bluetooth | Phone Web Bluetooth: no server in the control path, lowest latency, works offline. Telegram version built, then retired |
| Where the model runs | Cloud API, local Mac | Local (Ollama, Gemma): no cost, no internet dependency, about 2 s per request |
| Position estimate | Wheel encoders, IMU, dead reckoning from commands | Dead reckoning from reported wheel speeds: no purchase needed; drift accepted and labelled |
| Firmware updates over the air | Bluetooth upload, USB | USB only: the module has no reset line, its baud rate differs from the bootloader's, and BLE timing is too loose. A small on-board computer would solve it later |
| Straight-line driving | Encoders with closed-loop control, software trim | Software trim (15%): free, good enough for open-loop motors |
| Camera | ESP32-CAM (about $10), Pi Zero 2 W with camera (about $30–40), spare Android phone | Spare phone (Nexus 5, $0): camera, Wi-Fi, battery and screen in one. Its 2015 Chrome limits the page to old JavaScript and default camera settings |
| Where object detection runs | Pi 5 with Hailo-8L, Pi 5 processor, Mac mini M4, the camera phone | Mac mini (about 33 ms per picture): installs into one folder and changes nothing system-wide. The Pi is a shared home server, and its accelerator needs a kernel driver and compiled models. The Hailo fits a dedicated computer on the vehicle (section 8) |
| Camera authority | Steer from the camera, veto only, advise only | Veto plus target directions to the planner: a detector trained on eye-level photos is unreliable from 10 cm up (section 5), so it may stop the rover but never drive it |

## 5. Verification

Tests run on the rover on 2026-12-05 and 2026-12-06 (tiles and carpet, indoor).

| Test | What was checked | Result |
|---|---|---|
| T1 | Pause command during Explore and Follow (sent from a laptop over Bluetooth) | Pass: stopped on command |
| T2 | Speed against a tape measure at three speed settings | Measured (table below); planning value 36 cm/s ±20% |
| T3 | Forward refusal toward a door | Pass on Body 1.0.1: at 10 cm, forward steps refused immediately (`REFUSED forward: too close`), backing away still allowed. On 1.0.0 the rover also stopped (12–14 cm, never touched) but reported "step done" |
| T4 | Link-loss watchdog: start Explore, then send nothing | Pass: stopped after about 3 s, reported "link lost" |
| T5 | Turn calibration with the sensor (wall-band method) | 45° per step; 4 left + 4 right returned within 9° |
| T6 | Plain-English plans ("turn around", "drive 10 feet and do a 360") | Pass after adding deterministic expansion of distances and angles |
| T7 | Sensor accuracy and aim against a wall at 26 in (66 cm) | Reads 65–66 cm; aim within 3° after correcting the mount |
| T8 | Estimated motion in Explore and Follow on the display | Pass: rover and scene move with the real rover |
| T9 | Camera veto on the helper: a blocking picture, then a stale answer; Goal mode with the live camera | Pass: vetoed with the detector's box low and centred although the model called the path clear; in Goal mode "Camera veto: camera sees a chair close ahead"; no veto once the answer was older than 8 s |
| T10 | "Find a person" in Goal mode with the live camera | Not yet run |

**Measured performance** (hard floor, 2026-12-05)

| `speed` | Distance in 3 s from standstill | Speed |
|---|---|---|
| 130 (default) | 4 ft 8.5 in (1.43 m) | 1.6 ft/s (0.47 m/s) |
| 200 | 5 ft 8 in (1.73 m) | 1.9 ft/s (0.58 m/s) |
| 255 | about 8 ft (2.4 m), curved | about 2.7 ft/s (0.8 m/s), least certain |

Measured with the sensor (speed 130, trim 15, battery partly used): a 1 s step covers 29 cm and a 2 s step
62 cm, so about 33 cm/s steady minus about 4 cm of spin-up per step. Turns: `turnms` 395 gives about 45° per
step. The planning constants derived from these numbers are in the EICD, appendix A.

**Camera measurements** (Nexus 5 on the rover, 2026-12-06)

| Item | Result |
|---|---|
| Model answer per picture (Gemma, with the picture) | 1.7–2.2 s; since Brain 1.8.0 it runs in the background, and each picture is answered by the detector in about 0.3 s |
| Detector per picture (Mac mini M4) | YOLO26 nano 22 ms at 480 px; YOLO26 medium 33 ms at 640 px (80–90 ms including transfer) |
| Detector at floor level, 25% cut-off (98 pictures) | Chair named in a third of pictures with a chair in view, plus frequent wrong labels: train 25, cup 21, potted plant 18, suitcase 11 |
| Same, 45% cut-off (315 pictures) | Wrong labels mostly gone (cup 0, potted plant 1, suitcase 1), but "motorcycle" 37 and "train" 15 remained: the rover's own chassis at the bottom of the picture. Those labels are now ignored |
| Model says "not clear" | 6–9% of pictures, mostly on open floor (over-cautious, the safe direction for a veto). It also flags any object in view, even 2 m away, and patterned rugs (ISS-020) |
| Recognition range, camera raised to about 25 cm (large potted plant, distances from the sensor face by tape) | Recognised at 3 ft (90%, centred, pot base at 0.58 of the picture height); not recognised at 1 ft 6 in or 1 ft (mostly pot, few leaves). The camera leads to about 3 ft; the ultrasonic sensor finishes the approach |

**Defects:** each one found during development, with root cause, fix and verification, is in
`ROVER1-Issues-Log.md`. Open items are tracked there too.

## 6. Known limits and risks

| Limit | Effect | Mitigation now | Later |
|---|---|---|---|
| Open-loop motors | Distances ±20%, position drift | Calibration; estimate labelled as such | Encoders or visual odometry |
| Ultrasonic sensor | Misses thin or low objects | Forward refusal, slow speeds; camera veto | Depth estimation from the camera, bumpers |
| Camera fixed to the chassis, not on the sensor servo | The ultrasonic sweep does not move the camera; looking around means turning the whole rover (8 turns for a full circle, about 5 s each, so a find circles once and then roams) | Find turns the rover deterministically (EICD, section 10.4) | A camera small enough for the SG90 servo and sensor bracket (the camera phone is far too big and heavy), so camera and sensor look the same way |
| Object detector at floor height | Misses furniture, invents labels (trained on eye-level photos) | Confidence cut-offs, ignored labels, veto-only authority | Training on pictures taken from the rover |
| Bluetooth range ~10 m, one client | Operator must stay close | Watchdog stops the rover on loss | On-board computer with Wi-Fi |
| Model errors | Wrong or unsafe plans | Whitelist, clamps, firmware reflexes, visible plan | Evaluation set of requests |

## 7. Lessons learned

- State limits (range, accuracy, drift) before building, not after.
- Keep the safety-critical checks small and on the vehicle; let the clever parts be optional.
- A test that measures against something known (a wall, a tape) finds problems that watching does not.
- Every firmware change gets a smoke test before and after upload; two defects above came from one change.
- Ask "what happens if the processor hangs?" early. The first safety layers all ran in the same code; the hardware watchdog (1.2.0) closed that gap.
- Check what each part can actually see. Asked to find a chair, Goal mode only explored: its planner received the sensor distances, never the camera.
- A sensor trained for one viewpoint is unreliable from another. From 10 cm up, the detector called the rover's own chassis a motorcycle; give such a sensor a veto, not the wheel.

## 8. Edge deployment

**Today (home set-up):** only the safety layer runs on the vehicle. The model runs on a Mac mini and the page
server on a Raspberry Pi 5, both reached over the home network (`docs/ROVER1-Build-Environment.md`). If the
network fails, the rover stops safely, but it can no longer plan.

**In the field** the planner, its memory and the safety checks must ride on the vehicle, because there is no
home network and links can be slow, intermittent or absent.

| Need | Home set-up | Edge set-up |
|---|---|---|
| Planner (language model) | 8B model on a desktop computer | 1–8B model on an on-board computer; smaller models plan less well |
| Vision | None (ultrasonic only) | Camera plus an AI accelerator for object detection |
| Memory | None between runs; logs on the phone | On-board solid-state storage; a local vector database for retrieval (RAG) of past runs and mission notes |
| Safety checks | Pi guard + rover firmware | Guard on the on-board computer; firmware reflexes and watchdogs unchanged |
| Link | Bluetooth to a nearby phone | Optional; the vehicle must finish or abort the task on its own |

**Edge computer options** (public prices, US, December 2026):

| Option | Price | Runs | Notes |
|---|---|---|---|
| Raspberry Pi 5 + AI HAT+ (Hailo-8, 26 TOPS) | Pi 5 4 GB $110 + HAT $110 | Camera object detection on the accelerator; small language models (1–3B) slowly on the Pi's processor | The Hailo-8 does not run language models |
| Raspberry Pi 5 + AI HAT+ 2 (Hailo-10H, 8 GB) | Pi 5 4 GB $110 + HAT $130 | Vision, and language or vision-language models up to about 6B on the accelerator | Early reviews found the Pi's own processor often as fast for language models |
| NVIDIA Jetson Orin Nano Super developer kit | $399 (launched at $249) | 3–8B language models and vision on one board | A common starting point for on-vehicle generative AI |

The Pi 5 used here as the page server has 16 GB of memory, enough to hold an 8B model, but its processor runs one
only slowly; it is a stepping stone for edge tests, not a field computer.

Retrieval (RAG) is memory, not learning: the model looks up relevant past information before it answers, but
does not change. Learning from experience means training on the saved telemetry logs, which is a separate,
later step.

**Concept of operations for ROVER1:** indoor, operator within Bluetooth range, a lost link ends the task, no
mission data is kept. Vehicles that operate far away or under interference need different operating concepts,
reliability measures and hardware classes than a hobby rover; those are outside this public release.

**Next steps**
1. On-board camera (vision) and on-device inference.
2. Vision-language-action experiments inside the same guard and reflex layers.
3. A run log store and retrieval, so plans can use what happened on earlier runs.

---
Sorin Puscau, with Claude (Anthropic) as an AI pair engineer.
