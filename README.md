# ROVER1

A small rover used as a hands-on learning exercise in **LLM command and control**.

It is a hobby kit robot rover, and it looks like one. The point is not the hardware: it is a low-cost test bed for
the questions that matter in space, defense and autonomy programs. How do you let a language model command a
physical system without trusting it? What should stay deterministic on board? What happens when the link drops
or is delayed? How do you document and verify interfaces so someone else can pick the system up?

| The rover | From behind |
|---|---|
| ![ROVER1 from the front: ultrasonic sensor on its servo, the Nexus 5 Eye on a pole behind it](docs/photos/rover1-front-sensor-and-eye-2026-12-10.jpg) | ![ROVER1 from behind: UNO board with shield, BT16 Bluetooth module, battery, and the Eye showing its camera page](docs/photos/rover1-three-quarter-rear-2026-12-10.jpg) |

*The real rover: an ELEGOO kit car with an old Nexus 5 phone as its camera (the Eye).*

| Surface view | Radar view |
|---|---|
| ![Garden scene drawn from live sensor readings](web/ROVER1-Surface-View.png) | ![Radar sweep of sensor echoes with distance rings](web/ROVER1-Radar-View.png) |
| **Full page** | **Telemetry** |
| ![The whole phone page: views, modes, drive pad, speed, plain-English plans, versions](web/ROVER1-Full-Page.png) | ![Live telemetry: link, rover board, board health, sensors, motors](web/ROVER1-Telemetry.png) |

*The phone page. Both views are drawn from live sensor readings; Telemetry shows everything the boards report.*

## What it does today

- **Phone control over Bluetooth LE** (Web Bluetooth page): manual steps, autonomous Explore, Follow.
- **Plain-English commands through an offline model** (Ollama, Gemma, on a local computer). The model only
  proposes; a guard whitelists and clamps every command, and the rover's own firmware still refuses unsafe moves.
- **Observe-decide-act loop:** the model chooses one step at a time from a fresh sensor sweep.
- **Optional camera:** an old Android phone riding on the rover sends pictures to an object detector and the
  model. The camera can stop a planned forward step (veto) and, in Goal mode, lead the rover to a named object
  ("find a person"). It never drives the rover. Live view with labelled boxes on the control page.
- **Simulated "Surface" view:** a garden scene rendered from real telemetry (sensor echoes become obstacles;
  movement is dead-reckoned from wheel commands), plus a radar view.
- **Optional communications delay** to rehearse operating with a long round trip (as on a lunar link), which is
  why the deterministic on-board reflexes matter.

## How it is built (systems view)

![ROVER1 system block diagram: rover hardware, phone, Raspberry Pi 5 and Mac mini, with interface IDs](docs/images/ROVER1-System-Block-Diagram.svg)

A simple runtime-assurance pattern: the untrusted planner can only act through deterministic layers that bound
what it can do. Details, requirements, trades and test results are in
[`docs/ROVER1-Systems-Engineering-Notes.md`](docs/ROVER1-Systems-Engineering-Notes.md).

## Documents

| Document | Purpose |
|---|---|
| [`ROVER1-Start-Here.md`](ROVER1-Start-Here.md) | Set it up, in order; folder map |
| [`docs/ROVER1-Systems-Engineering-Notes.md`](docs/ROVER1-Systems-Engineering-Notes.md) | Requirements, architecture, trades, verification, lessons learned |
| [`docs/ROVER1-EICD.md`](docs/ROVER1-EICD.md) | Interface control document: electrical, protocol, timing |
| [`docs/ROVER1-User-Guide.md`](docs/ROVER1-User-Guide.md) | Every control and command, in plain words |
| [`docs/ROVER1-Wiring-Schematic.md`](docs/ROVER1-Wiring-Schematic.md) | Pins and wiring; KiCad reference schematic in `kicad/` |
| [`docs/ROVER1-Security-Notes.md`](docs/ROVER1-Security-Notes.md) | What is exposed, what protects it, known gaps |
| [`docs/ROVER1-Build-Environment.md`](docs/ROVER1-Build-Environment.md) | Exact tool, library and model versions |
| [`ROVER1-Changelog.md`](ROVER1-Changelog.md) | Releases and part versions |
| [`ROVER1-Issues-Log.md`](ROVER1-Issues-Log.md) | Defects found, root causes, fixes, verification, open items |
| [`ROVER1-Programmatics.md`](ROVER1-Programmatics.md) | Schedule (2 days, about 12 hours), labor, tools, hardware costs |
| [`ROVER1-Credits.md`](ROVER1-Credits.md) | Manufacturers, tools, trademarks |

## Where it is going

Next steps, all at no extra cost where possible: proving the camera's find and veto on real runs, depth estimation
from the camera for thin obstacles, voice commands, **on-device inference**, then vision-language-action
experiments (the model sees, decides and acts, still inside the same safety layers).

## Honest limits

A learning prototype, not a product: open-loop motors (distances about ±20%), an ultrasonic sensor that misses
thin and low objects, an object detector that is unreliable from floor height, and about 10 m of Bluetooth range. Full list: user guide, section 2; engineering risks and
mitigations: systems engineering notes, section 6.

---
Built by Sorin Puscau with Claude (Anthropic). Code and docs: MIT license (`LICENSE`). Hardware: ELEGOO Smart
Robot Car Kit V3.0 Plus (see credits). Not affiliated with any manufacturer named here.
