# ROVER1 issues log

Every defect, gap and open item found while building and testing ROVER1: what was seen, why it happened, what
fixed it, and how the fix was checked. Newest first within each table. Versions refer to `ROVER1-Changelog.md`;
tests (T1 to T8) and requirements (R1 to R12) refer to `docs/ROVER1-Systems-Engineering-Notes.md`.

**Severity:** High = could cause unsafe motion or a wrong report of what the rover did. Medium = wrong data or a
broken feature. Low = cosmetic or documentation.

## Fixed

| ID | Date | Severity | Found by | What was seen | Root cause | Fix (version) | Verified by |
|---|---|---|---|---|---|---|---|
| ISS-015 | 2026-12-05 | Medium | Owner, on the phone | Chip temperature in Telemetry read about −105 °C (first report right, every later one wrong) | Firmware switched the ADC reference between temperature and supply readings and waited only 3 ms; the AREF capacitor had not settled | Wait 20 ms after switching, discard 4 readings, average 8 (firmware 1.2.1) | Reproduced on 1.2.0 over USB with the status stream on; on 1.2.1, six reports in a row read 28–29 °C and 5.19–5.21 V |
| ISS-014 | 2026-12-05 | High | Design review (owner question: "is there a reset if memory fills?") | A firmware freeze would have left the motors running: every safety check ran inside the same code | Hardware watchdog not enabled | Hardware watchdog: interrupt stops the motors after 1 s, chip resets 1 s later; `reset` command; reset cause reported (firmware 1.2.0) | Reset returns as 1.2.0 with settings kept, no reset loop; upload still works afterwards; a 2.3 s scan does not trip it. Forced-freeze test still open (ISS-O1) |
| ISS-013 | 2026-12-05 | Medium | Owner review of screenshots | Readings on the page had no unit; viewers could not tell cm from inches | Unit only implied | "cm" shown after each reading (page 1.0.2) | Screenshots re-rendered and checked |
| ISS-012 | 2026-12-05 | Low | Owner review of the repository | An incomplete 3D render of the rover's board (outline and headers only) was in the public files | Left over from an early commit; not reviewed before staging | Render removed | `git ls-files` no longer lists it |
| ISS-011 | 2026-12-05 | High | Test T3 (forward refusal at a door) | Rover stopped 12–14 cm from the door, but the step was reported as "step done" | When the step's time ran out, the "too close" event was overwritten | Check distance before a step starts, end the step on refusal, reply `REFUSED forward: too close` (firmware 1.0.1, page 1.0.1) | T3 repeated at 10 cm: refused immediately, backing away still allowed |
| ISS-010 | 2026-12-05 | Low | Writing the EICD against the code | Interface document listed old defaults (turn 250 ms, trim 0, turn bias 65) | Document not updated after calibration | Defaults corrected to 395 / 15 / 35 (EICD rev B) | Checked line by line against the firmware's defaults table |
| ISS-009 | 2026-12-05 | Medium | Owner, on the phone | Explore and Follow showed nothing moving; only manual steps updated the display | Page could not see motion it did not command | Firmware reports motor power (`pwm=L,R`) 4 times a second; the page estimates motion from it | Owner confirmed the rover moves in Surface view in every mission |
| ISS-008 | 2026-12-05 | Medium | Owner, on the phone | Radar dots and display froze in Explore | `watch` was a toggle: a second client connecting turned the status stream off | `watch` always turns it on, `watch off` turns it off (firmware 1.0.0); page also re-sends it | Owner confirmed dots move in Explore |
| ISS-007 | 2026-12-05 | High | Bench testing | Rover sometimes stopped with "link lost" while still connected | A timestamp could be 1 ms in the future, so the elapsed-time subtraction wrapped to a huge number | Separate "heard anything" flag instead of the timestamp trick (firmware 1.0.0) | T4 link-loss test and hours of driving without a false stop |
| ISS-006 | 2026-12-05 | Medium | Bench testing | A command sent during a scan was rejected as unknown (`scanhb`) | Bytes arriving during a slow command were appended to the command still being handled | Command copied out of the buffer before it runs (firmware 1.0.0) | Scans with heartbeats running, no rejected commands |
| ISS-005 | 2026-12-05 | Medium | Test T7 (wall at 66 cm) | Sensor aimed 13° off centre | The sensor mount's screws had come loose | Servo horn re-seated (mechanical) | T7 repeated: aim within 3°, reads 65–66 cm |
| ISS-004 | 2026-12-05 | Medium | Bench measurement | IR remote produced about 15 false button presses per second while the sensor swept | Servo motor electrical noise corrupts the IR receiver | IR remote removed from the firmware (the receiver stays on the board, unused) | No false commands since; schematic marks it unused |
| ISS-003 | 2026-12-05 | Low | Owner, on the phone | Turned rover pictures barely visible in Surface view; obstacle pins too faint | Turn pose shown too briefly; pins small with no labels | Turn pose held for the turn time + 0.7 s; pins taller with distance labels (page) | Checked on the phone |
| ISS-002 | 2026-12-05 | Low | Owner review | Garden rover drawn too thin and small | Sprite proportions | Sprites trimmed automatically, sturdier body, wider on screen (page) | Checked on the phone |
| ISS-001 | 2026-12-05 | Low | Visual review | A bright notch at the left edge of the panorama | Glare in the source picture | Tool option trims 5% of the left edge (tools/scenery_assets.swift) | Panorama checked |

## Open

| ID | Severity | Item | Why it matters | Plan |
|---|---|---|---|---|
| ISS-O1 | High | Forced-freeze test of the hardware watchdog not yet run (R12 partially verified) | Proves the motors stop if the code hangs, which is the reason the watchdog exists | Temporary test build with a command that deliberately hangs; run wheels-up on USB; then reload the normal firmware |
| ISS-O2 | Medium | Free memory reaches 486 bytes during a scan, below the 500-byte margin set for new features | Too little free memory crashes the chip, and the watchdog would then reset it mid-drive | Check the compile report and Board health before adding features; trim strings if needed |
| ISS-O3 | Medium | The phone's STOP button has been used routinely but never recorded as a formal test (R4) | The requirement is verified with the laptop's pause command only | Short recorded test: Explore and Follow, stop from the phone, note the result |
| ISS-O4 | Low | Line tracker polarity (what 1 and 0 mean on each floor type) not characterised | The edge guard depends on it; it is switched off by default | Measure on tile, carpet and a table edge |
| ISS-O5 | Low | Bluetooth range not measured (about 10 m assumed) | The operator must stay in range; the watchdog covers a lost link | Walk-away test, recording where the link drops |
| ISS-O6 | Low | Bluetooth module has no pairing; anyone nearby can connect when the operator is not connected | See `docs/ROVER1-Security-Notes.md` | Accepted for a home prototype; a module with pairing or an on-board computer would fix it |
| ISS-O7 | Low | After a USB upload or power-on, the reset cause reads "power-on or reset button" | The board's boot code clears the chip's reset flags first; reset-command and watchdog resets are still named correctly | Accepted; documented in the EICD |

## How issues are handled

1. Reproduce it, and write down the symptom before guessing at a cause.
2. Find the root cause in the code or hardware, not just a workaround.
3. Fix it in the smallest change, give it a version, and note it in the changelog.
4. Firmware: smoke test before and after every upload.
5. Verify against the original symptom, and record the result here and in the requirements matrix.
