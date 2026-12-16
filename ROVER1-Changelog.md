# ROVER1 changelog

Each release lists the version of every part. Versions follow semantic versioning (major.minor.patch):
major = incompatible change, minor = new feature, patch = fix.

Part names (since 2026-12-08): **Console** = control page (`web/index.html`), **Brain** = Pi helper (`pi/`), **Eye** = camera page (`web/eye.html`), **Body** = rover firmware (`sketches/robo_car/`). Older entries were relabelled; the firmware still prints `FW x.y.z` for its `version` command.

## Brain 1.11.0, Console 1.10.0, Eye 0.10.0: outlines on the big view at the Live rate (2026-12-12)
- First test: the outlines showed only in the small inset. At the Live rate they now go on the big view: on the camera phone over the live video (about 0.2 s behind it), and on the console the analysed pictures themselves fill the view (about 3 a second). At 1, 2 and 4 s the inset stays, because outlines on a newer frame would land in the wrong place. The Eye tells the Brain when it is at the Live rate, and answer times now carry milliseconds so the console sees every answer.

## Brain 1.10.0, Console 1.9.0, Eye 0.9.0: object outlines (2026-12-12)
- The detector may now send each object's outline (`mask`) from a segmentation model such as YOLO11m-seg on the Mac mini. The Brain checks it and passes it on; the camera phone and the console fill each object in its own colour with a small label, instead of a box (a plain detector still gets yellow boxes). Outlines are for display only: driving and the veto still use the box.
- Eye: new "Live" setting after 4 s. The next picture goes as soon as the last answer is back, so the console's analysed picture updates about 3 times a second instead of once.
- Considered and not chosen: the Pi's Hailo-8L. It stays at home like the Mac, so frames make the same Wi-Fi trip, and YOLO11m-seg would need compiling with Hailo's tools. It fits a computer riding on the rover later.

## Console 1.8.1: part names (2026-12-08)
- The footer and telemetry now say Console, Brain and Body instead of Page, Helper and Rover firmware. No behaviour change; Brain 1.9.0 and Body unchanged.

## Brain 1.9.0: find roams instead of spinning (2026-12-07)
- A find circled the room (8 turns), drove one step, then circled again, so about 90% of a 20-step run was turning (ISS-022). Now it circles once, then roams forward while the sensor reads 60 cm or more and turns toward the more open side only at an obstacle. A camera veto while roaming turns instead of ending the run. With no fresh camera picture a find stops and says so, instead of letting the model guess. No page or firmware change.

## Console 1.8.0: desktop mission console (2026-12-07)
- On screens 1180 px or wider: camera large with Sim and Radar beside it (all live at once), Plan/Goal with a tall step list, drive deck under the views, Telemetry docked as a side panel. Arrow keys step; Space or Esc = STOP. The phone layout is unchanged.

## Brain 1.8.0, Eye 0.8.0: faster find (2026-12-07)
- "Find the dog" took about 4.5 s per step, mostly waiting for the model's 2 s description of each picture. The detector (about 0.1 s) now answers each picture at once; the model runs in the background at most every 3 s and its "not clear" flag is used only while its picture is under 5 s old. Measured: 0.3 s per picture instead of 2.2 s.
- Camera page looks every 1 s by default (1, 2 or 4 s).
- After a full search circle the rover moves to a new spot with 45 cm or more of room (was more than 60 cm, which kept it spinning at 60 cm).

## Brain 1.7.2: the target no longer triggers the model's veto (2026-12-07)
- Second find run: search (4 turns), plant spotted, two forward steps from 201 cm to 60 cm, then a false veto: the model said "plant directly ahead, not clear" and the plant's box (0.00 to 0.58) sat just outside the centre band, so the flag counted. Now a box covering the centre line, or the goal's target anywhere in view, explains the model's flag (ISS-020 follow-up).

## Console 1.7.1, Brain 1.7.1: no more left-right ping-pong (2026-12-07)
- A target whose box covers the centre of the picture counts as straight ahead; a target near the middle gets a half turn (the page stops the turn about halfway), because a full 45-degree turn swung the plant from one side of the camera's view to the other (ISS-021). No firmware change.
- Each Goal decision is written to the capped text log, so runs can be scored afterwards.

## Console 1.7.0, Brain 1.7.0: clearer page, find steers in code (2026-12-07)
- Page: the Plan/Goal box sits right under the view card, so the camera and the steps are on one screen. New steps scroll inside the step list instead of jumping the page. Each step leads with the move; sensor and camera details on a small second line. While a plan or goal runs, Cancel becomes a red Stop that also stops the rover. Smaller drive pad; the browser check line shows only when something is wrong.
- Find: search, steering and approach are decided by the helper, not the model (in a test the model turned right toward a dog on the left). The whole rover turns 45 degrees per step to look around, up to a full circle, then moves to a new spot, because the camera is fixed to the chassis and does not sweep with the sensor.

## Brain 1.6.2: camera leads, sensor finishes (2026-12-07)
- Calibration with the raised camera: a large plant is recognised at 3 ft but not at 1 ft 6 in or 1 ft. Box size could not judge distance (a tall plant fills the picture from 3 ft).
- Find now hands over: once the target was straight ahead in the last 20 s and drops out of view, the rover keeps going on the ultrasonic sensor and counts it found at 45 cm. The box-size rule is removed.
- The text log records each box (label, confidence, position) for calibration; it stays capped at about 300 KB.

## Brain 1.6.1: find no longer vetoes its own target (2026-12-07)
- The model's "not clear" vetoes only when the detector names nothing ahead; boxes spanning the picture (a rug read as "bed") and the goal's own target never veto. The sensor's 25 cm block and the firmware's 15 cm refusal still stop the approach (ISS-020).
- Camera prompt: rugs, mats and floor patterns are floor. A goal like "find" with no object replies "Find what?". An empty camera list means "on, nothing recognised", not "off".

## Console 1.6.0, Brain 1.6.0, Eye 0.7.0: boxes on the right picture (2026-12-07)
- Boxes were drawn over the live picture, 2 to 3 s newer than the one analysed, so they landed in the wrong place once the rover or camera moved. Both pages now show the analysed picture with its boxes as a small framed inset; the big view stays live without boxes.
- Helper: `GET /frame/analysed` returns that picture (memory only, replaced by the next). The text-only camera log is capped at about 300 KB (oldest half dropped) and now records the date.
- The detector itself is unchanged (kept as is for the proof of concept).

## Eye 0.6.0: picture first (2026-12-07)
- Full screen on Start; one status line at the top (red when blocked) instead of the large card.
- Buttons hide after 5 s while running; tap the picture to show them. Round Start/Pause, camera switch icon, and one button that cycles 2, 4 or 8 s (default 2 s, remembered).
- Explanation shown only before the first Start. How pictures are sent is unchanged.

## Console 1.5.0 and Brain 1.5.0: find an object in Goal mode (2026-12-06)
- Goal mode now gets the camera's recognised objects (label, left/ahead/right, size) with the sensor reading. A goal that names a detector object ("find a person", "find the dog") makes the model turn toward it when seen and scan in 45-degree turns when not.
- "Found" is decided in code, not by the model: the target is centred and fills at least 45% of the picture height, or the sensor reads 45 cm or less while it is ahead.
- The helper waits (up to 7 s) for a camera answer taken after the last move, so the model never steers by a view from before a turn. Safety is unchanged: camera veto, the helper's 25 cm block and the firmware's 15 cm refusal.
- Camera veto: only detections at 60% or higher can veto.
- Detector labels for outdoor vehicles are ignored: the camera sees the rover's own chassis and called it a motorcycle or a train (ISS-019).
- First real run (before this release) showed why it was needed: asked to find the chair, the rover only explored, because neither Plan nor Goal mode could see the camera; the detector named the chair in 3 of 110 floor-level pictures.

## Console 1.4.0 and Brain 1.4.0: camera veto (2026-12-06)
- Camera veto on forward steps in Plan and Goal modes: a forward step is blocked when the latest camera answer (at most 8 s old) says the path is not clear, or the detector sees an object low and in the middle of the picture. It only stops, never steers. Manual buttons and STOP are unchanged.
- Fails open: with no fresh camera answer there is no veto; the ultrasonic sensor and the firmware's forward refusal stay the primary protection.
- Verified: a test picture the model wrongly called clear was still vetoed by the detector (bus low and centred); in Goal mode a forward choice became "Camera veto: camera sees a chair close ahead" from the rover's live camera.

## Console 1.3.0, Brain 1.3.0, Eye 0.5.0 (2026-12-06)
- Control page views are now Sim (the simulated surface), Cam and Radar. Cam shows the camera phone's newest frame (about every 0.7 s) with the detector's labeled boxes and the model's line; it says when the camera has paused.
- Helper: `POST /frame` and `GET /frame/latest` relay the newest frame in memory only (never written to disk). A text-only test log (`see_log.jsonl`, git-ignored) records each camera answer.
- Eye page: back/front camera switch, sends a small frame for Cam, and 640 x 480 pictures for analysis. Reference detector moved to YOLO26 medium at 640 px (about 33 ms on the M4).

## Brain 1.2.0 and Eye 0.2.0 (2026-12-06)
- Optional object detector: if `ROBO_YOLO_URL` is set, the helper asks a YOLO service (YOLO26 nano, about 20 ms on an M4 Mac mini) for labeled boxes, passes the list to the offline model with the picture, and returns the boxes to the page.
- Eye page draws the labeled boxes over the live camera view. The YOLO service is not part of this repository (Ultralytics is AGPL-3.0); the helper only calls it over HTTP.

## Brain 1.1.0 and Eye 0.1.0 (2026-12-06)
- New `web/eye.html`: camera page for an old phone riding on the rover (reference: Nexus 5, Chrome 44). Every 2, 4 or 8 s it sends one picture to the helper and shows what the offline model sees and the move it would suggest. See only: nothing is sent to the rover.
- Helper: `POST /see` (picture in, description and suggested move out). A forward suggestion is dropped when the model itself says the path is not clear.
- Found while testing: Chrome 44 crashes when the page asks for a camera size; the page now asks for the default size.

## Console 1.2.2 (2026-12-05)

- Small labels use the engineering terms: Plan = **open loop** (no feedback while running), Goal = **closed
  loop** (scan after every step).

## Console 1.2.1 (2026-12-05)

- The two ways to give plain-English commands are labelled by what you give them: **Plan** ("Fixed steps":
  the model returns the whole list once and it runs without looking again) and **Goal** ("Live loop": scan,
  decide one step, act, repeat). Previously "Plan" and "Live loop".

## Body 1.2.1 (2026-12-05)

- Fix: chip temperature read about −105 °C on every report after the first. Switching the ADC reference
  needs the AREF capacitor to settle; 1.2.0 waited 3 ms. Now waits 20 ms, discards 4 readings, averages 8.
  Verified: steady 28–29 °C and 5.19–5.21 V over repeated reports. Console 1.2.0 and Brain 1.0.0 unchanged.
- Measured: free memory 558 bytes idle, 486 bytes at the deepest point (during a scan).

## 1.2.0 (2026-12-05)

| Part | Version |
|---|---|
| Rover firmware | 1.2.0 |
| Phone page | 1.2.0 |
| Helper on the Pi | 1.0.0 (unchanged) |

- Firmware: hardware watchdog. If the code stops responding for 1 s, an interrupt stops the motors; 1 s later
  the chip resets. Before this, a firmware freeze would have left the motors running.
- Firmware: `reset` command restarts the chip (motors stop, settings kept); `RESET <cause>` printed at start.
- Firmware: `DIAG` board health line every 2 s while the status stream is on, and on `diag`: chip temperature
  (approximate), 5 V supply, main loop rate, free memory, uptime, clock, last reset cause.
- Page: Board health section and a two-tap Reset board button in Telemetry.
- Verified on the rover: reset returns as 1.2.0 with settings kept, no reset loop; upload still works after a
  watchdog reset; a 2.3 s scan does not trip the watchdog. Not yet verified: a forced freeze (needs a test build).

## Console 1.1.0 (2026-12-05)

- Telemetry button next to the mission clock opens a live telemetry panel (updates 4 times a second): link
  statistics, rover board (firmware, mode, last event, settings), distance sensor, motor power with estimated wheel
  speed, line tracker, helper and model. It lists what this hardware cannot measure.
- Data log of every line received and command sent, saved on the phone as CSV.
- No firmware change: everything shown comes from the existing status, scan and settings replies.

## Console 1.0.2 (2026-12-05)

- Distance readings show their unit (cm). Body 1.0.1 and Brain 1.0.0 unchanged.

## 1.0.1 (2026-12-05)

| Part | Version |
|---|---|
| Rover firmware | 1.0.1 |
| Phone page | 1.0.1 |
| Helper on the Pi | 1.0.0 (unchanged) |

- Firmware: a forward step is checked before it starts and refused at once if something is within 15 cm.
- Firmware: a refusal ends the step and replies `REFUSED forward: too close` (or `edge`); it is no longer reported
  as `step done`. Found by test T3.
- Page: shows the refusal and does not animate a refused step.

## 1.0.0 (2026-12-05)

| Part | Version | Where it shows |
|---|---|---|
| Rover firmware | 1.0.0 (settings layout `0x5F`) | `version` command; bottom of the phone page |
| Phone page | 1.0.0 | Bottom of the page |
| Helper on the Pi | 1.0.0 | `/ask/health`; bottom of the page |
| Mac tools (`robo.py`, `tools/`) | released with the repository | — |

**Firmware**
- Modes: Explore, Follow, Manual steps, Paused; settings stored in EEPROM.
- Reflex: refuses to drive forward into anything closer than 15 cm.
- Link-loss watchdog: stops after 3 s without a message from the operator (`hb` heartbeat).
- `scan` sweep command; status stream with wheel speeds (`pwm=L,R`) at 4 Hz.
- Calibration settings: `trim` (straight driving), `turnms` and `turnbias` (45° turns).
- `version` command; `watch` always switches the status stream on (`watch off` turns it off).
- Fixed: false "link lost" stops (timestamp wrap); commands corrupted by a heartbeat arriving mid-scan.

**Phone page**
- Web Bluetooth control: round drive pad, Explore / Follow, speed.
- Surface view (painted garden) and Radar view built from live telemetry; motion estimated in every mode.
- Plain-English plans and an observe-decide-act loop through the helper.
- Optional per-version communications delay; versions listed in `web/missions.json`.

**Helper (Pi)**
- Turns plain English into whitelisted, clamped commands; deterministic expansion of distances and angles.
- Decides one step at a time for the loop, with a 25 cm forward block.
- Model address and name set in `robocar.env`.
