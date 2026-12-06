# ROVER1 changelog

Each release lists the version of every part. Versions follow semantic versioning (major.minor.patch):
major = incompatible change, minor = new feature, patch = fix.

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
