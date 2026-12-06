# ROVER1 programmatics

Schedule, labor, resources, tools and cost for release 1.2.1, written the way a program review would ask for
them. Hours come from the session timestamps of the build log, not from memory. Figures marked "estimate"
show how they were worked out.

## 1. Summary

| Item | Value |
|---|---|
| Calendar time | **2 days**: Friday 2026-12-04, 15:14 to Saturday 2026-12-05, 22:16 (Arizona time) |
| Hands-on hours | **About 12 hours** in four working blocks (detail in section 2) |
| People | 1: the owner, acting as program manager, systems engineer and test operator |
| AI tools | Claude Code (pair engineer), Gemini (scenery images), a local open model (in the product) |
| New spending | **$0**: everything was already owned (section 6) |
| Cost to reproduce from scratch | **About $70** for the rover kit, if you already have a phone and a computer (section 7) |
| Output | 3 software parts at version 1.2.x, 53 files, about 3,600 lines of code, about 15,700 words of documents, 32 commits |
| Defects found and fixed | 15, all recorded with root cause and verification (`ROVER1-Issues-Log.md`) |

## 2. Schedule

| Block | When | Hours | Main work |
|---|---|---|---|
| 1 | Fri 12-04, 15:14 to 16:55 | 1.7 | Toolchain, pin map, motor and sensor bring-up, first explorer firmware, Bluetooth link |
| 2 | Fri 12-04, 20:06 to 20:34 | 0.5 | Live tuning over Bluetooth from the Mac |
| 3 | Sat 12-05, 11:00 to 15:23 | 4.4 | Phone control page, watchdog, offline AI plans, calibration with the sensor, Surface view, scenery |
| 4 | Sat 12-05, 16:54 to 22:16 | 5.4 | Motion display, naming, release engineering: versions, ICD, requirements, tests, telemetry, hardware watchdog, issues log, git clean-up |
| | **Total** | **11.9** | |

Hours are measured from the build log: time between messages, with breaks over an hour treated as off work.
Time spent on the owner's side inside a block (generating images, moving the rover, photographing) is included;
assembling the kit before the first session is not.

## 3. Where the time went

| Work | Hours | Share |
|---|---|---|
| Documents, interface control, requirements, release and git | 4.0 | 34% |
| Firmware and safety testing (uploads, smoke tests, watchdog, refusal tests) | 2.2 | 18% |
| Hardware bring-up (pins, motors, sensor, Bluetooth, mounting) | 2.0 | 17% |
| Phone page (Surface and Radar views, telemetry) | 1.3 | 11% |
| Conversation, planning and decisions | 0.8 | 7% |
| Scenery art (image generation, painted garden, names) | 0.7 | 6% |
| Telegram and Pi services (built, then retired) | 0.6 | 5% |
| Offline AI (model, guard, plans, live loop) | 0.3 | 3% |

Estimate: each stretch of work was classified automatically by the files and tools it touched, so treat the
shares as approximate (about ±5 points).

**Most consuming:** making the work reviewable, not making it work. Documents, the interface control document,
the requirements matrix, versioning and the release clean-up took about a third of the hours. Hardware
bring-up and safety testing came next; both are hands-on and cannot be sped up much, because every firmware
change is uploaded over USB and smoke tested before and after.

**Rework:** about 0.6 hours went into a Telegram control path that was built and then retired in favour of
direct Bluetooth from the phone (trade study in `docs/ROVER1-Systems-Engineering-Notes.md`).

## 4. Resources

| Resource | Role | Notes |
|---|---|---|
| Owner | Program manager, systems engineer, test operator | Decisions, hardware handling, test set-ups, reviews |
| Claude Code (Anthropic) | AI pair engineer | Code, documents, test scripts, analysis; every change reviewed and tested on the rover |
| Gemini (Google) | Image generation | Moon and defense scenery for the private versions; the public garden is drawn in code |
| Gemma, run locally with Ollama | Planner inside the product | Turns plain English into rover plans; offline, no per-use cost |
| Laptop (Mac) | Development, firmware uploads | Owned |
| Small desktop computer (Mac) | Runs the offline model | Owned |
| Raspberry Pi 5 (16 GB memory, 512 GB microSD) | Serves the phone page and the helper | Owned; already running other home services |
| Android phone | Operator console (Chrome, Web Bluetooth) | Owned |
| Free software | arduino-cli, KiCad, Python, Ollama | No licence cost |

## 5. AI tool efficiency

Rough comparison, as an estimate: writing about 3,600 lines of tested embedded, web and Python code by hand at
25 to 50 lines an hour, plus about 15,700 words of technical documents at 250 to 500 words an hour, comes to
**roughly 100 to 200 hours** for one person. This version took **about 12 hours**.

What the comparison leaves out, to keep it honest:
- The AI did not remove hands-on work: uploads, wiring, measurements and test set-ups took the same time as they
  would without it.
- Every AI-written change still needed the owner's review and a test on the real rover; 15 defects were caught
  that way, several of them in AI-written code.
- Some output would not have been written at this depth by a solo hobbyist (formal ICD, requirements matrix),
  so the "by hand" figure is the cost of the same scope, not of a typical hobby build.

Tool costs: Claude Code and Gemini were used on existing subscriptions, which are not metered per project; the
local model has no per-use cost. No paid cloud service is needed to run the rover.

## 6. Hardware: sunk cost (already owned)

Nothing was bought for this version. The rover kit, the Raspberry Pi, both computers and the phone were already
on hand, so the program's new spend is $0. The kit is the only item bought specifically for robotics.

## 7. Hardware cost for someone starting from scratch

Public prices, US, as of December 2026. Prices change; check the seller.

| Item | Needed? | Price (USD) | Notes |
|---|---|---|---|
| ELEGOO Smart Robot Car Kit V3.0 Plus (the kit used here) | Required | $69.99 | Includes the board, motor driver, sensor, servo, line tracker, Bluetooth module, battery pack and charger |
| Android phone with Chrome | Required | Most people own one | iPhones do not support Web Bluetooth in Safari or Chrome |
| A computer | Required | Most people own one | Uploads firmware; can also serve the page and run the offline model |
| Raspberry Pi 5, 4 GB | Optional | $110 | Only to keep the page server running all the time; any computer can do it |
| Computer with 16 GB of memory for the offline model | Optional | Already owned here | Only for plain-English commands; driving works without it |

**Minimum to reproduce this version: about $70**, plus a phone and a computer.

## 8. Older kit (used here) versus the newer kit

| | V3.0 Plus (this project) | V4.0 with camera (newer) |
|---|---|---|
| Price | $69.99 | $75.99 |
| Board | UNO R3 compatible | UNO R3 compatible |
| Sensing | Ultrasonic sensor on a servo, line tracker | Ultrasonic, line tracking, plus a camera |
| Control | Bluetooth module, IR remote | Phone app over the kit's wireless link, IR remote |
| What it would add here | (baseline) | A camera on board, the missing piece for the vision step (vision-language-action) |

The newer kit costs about $6 more and adds a camera, which is the next capability on the roadmap. It would need
new pin mapping, a new interface document revision and re-verification; the guard, the reflexes and the
documentation approach carry over. Check ELEGOO's product page for the current parts list before buying.

## 9. Lessons for planning the next version

- Budget about a third of the hours for documents and verification from the start; it is where the time went.
- Hands-on hardware steps set the pace; batch firmware fixes so each USB upload carries several.
- State limits (range, accuracy, drift) before building: it avoids building the wrong thing.
- Keep the AI as a pair engineer, not an oracle: review and test every change on the hardware.

Sources for prices: [ELEGOO V3.0 Plus](https://us.elegoo.com/products/elegoo-smart-robot-car-kit-v-3-0-plus),
[ELEGOO V4.0 with camera](https://us.elegoo.com/products/elegoo-smart-robot-car-kit-v-4-0),
[Raspberry Pi 5 pricing, 2026](https://www.thepricer.org/how-much-does-a-raspberry-pi-5-cost/).

---
Sorin Puscau, with Claude (Anthropic) as an AI pair engineer.
