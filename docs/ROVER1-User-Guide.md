# ROVER1 user guide

How to charge, connect, drive, tune and update the robot rover (ELEGOO Smart Robot Car Kit 3.0 Plus with
custom firmware and a phone control page). Technical details are in
[ROVER1-EICD.md](ROVER1-EICD.md); wiring is in [ROVER1-Wiring-Schematic.md](ROVER1-Wiring-Schematic.md).

## 1. What it does

| Mode | What happens |
|---|---|
| **Explore** | Drives around on its own. The sensor sweeps left to right like a radar, the rover slows and curves away from things, and turns around when blocked. |
| **Follow me** | Locks on to the nearest thing in front (your feet or hand) and keeps about 30 cm away: comes closer when you step back, backs off when you step in. |
| **Steps** | One tap = one short move: forward/back about 0.6 s, or a turn of about 45°. |
| **STOP** | Stops the wheels and centres the sensor. |

When switched on, the rover **waits** (it does not drive off by itself).

## 2. Know its limits first

- **Bluetooth range is about 10 m** from your phone, less through walls. Stay in the same or the next room.
- **If the phone loses the link, the rover stops by itself within 3 seconds** (link-loss watchdog).
- **The sensor misses low, thin and soft things:** chair bases, chair and stool legs, plant stands,
  fabric. Expect occasional bumps; when it's stuck it backs out after about 2 seconds.
- **One controller at a time:** the phone, the Mac or the Pi, never two at once.
- **The camera is optional and advisory.** It recognises people and pets far better than furniture from floor
  height, and each answer is about 2 s old. Follow me ignores it and follows whatever is nearest.
- **Stair guard is off** until the floor sensors are tested on your floors. Keep it away from stairs.
- The TV-style IR remote is **not supported** (the servo's electrical noise blocks it).

## 3. Charging and power

1. Charge the battery pack through its **micro-USB port** (on the battery box). This port only charges.
2. The pack switch turns the rover on. **The motors only work with the pack switched on**; USB from a
   computer powers the board and sensors but not the wheels.
3. A full charge gives about 2 hours.

## 4. First-time phone setup (Android, Chrome)

Only Chrome can use Bluetooth from a web page. DuckDuckGo, Samsung Internet and others can't.

1. Connect the phone to the **home Wi-Fi**.
2. In Chrome, open `chrome://flags/#unsafely-treat-insecure-origin-as-secure`.
3. In the text box enter exactly `http://YOUR-PI-IP:8088`, set the dropdown to **Enabled**, then tap **Relaunch**.
4. Android settings → Apps → Chrome → Permissions: allow **Nearby devices**. Keep **Location** on in quick settings.
5. Optional: in Chrome's ⋮ menu choose **Add to Home screen** for an app icon.

## 5. Driving it

1. Switch the rover on (Bluetooth module plugged in, its light blinking).
2. Open **http://YOUR-PI-IP:8088** in Chrome.
3. Tap **Connect to rover**, pick **ELEGOO BT16**, tap **Pair**.
4. The header shows **Linked over Bluetooth** and the mission clock starts.
5. Tap **Explore** or **Follow me**. Tap **STOP** any time.

### Reading the screen

![The whole phone page: views, modes, drive pad, speed, plain-English box, versions](../web/ROVER1-Full-Page.png)

| Element | Meaning |
|---|---|
| ROVER1, mission clock | Time since you connected |
| Telemetry button | Opens the live telemetry panel (see below) |
| Link light | White = live data; amber with "No data for N s" = the rover stopped answering |
| Radar scope | What the sensor sees: dots for left, ahead and right at their real distance (rings at 50 cm, 1 m, 1.5 m) |
| Left / Ahead / Right numbers | Distances in cm; "far" = nothing in range |
| Dot / number colour | White = clear, amber = under 1 m, red = inside the stop distance |
| Dashed red ring | The rover's stop distance |
| Shaded outline + small dots | Last sensor sweep (**Look around** button, or every step of a Goal): shaded = open space, dots = echoes. Fades after 10 s. Misses thin and soft things |
| Sweep line | Moves wide in Explore, narrow in Follow, still when stopped |
| Mode / Last event | Current mode and what it just did ("Path clear", "Obstacle, turning away") |
| Step arrows (round pad) | One move per tap; the red disc in the middle is STOP |
| Speed − / + | Changes top speed by 10, saved on the rover |

### Surface view (simulation)

| Surface | Radar |
|---|---|
| ![Garden scene drawn from live sensor readings](../web/ROVER1-Surface-View.png) | ![Radar sweep of sensor echoes with distance rings](../web/ROVER1-Radar-View.png) |

The card at the top opens on **Surface**: a simulated garden seen from behind the rover, built from real data.
Obstacles appear where the sensor got echoes (after **Look around**, each Goal step, and while exploring),
amber under 1 m, red inside the stop distance. The three labelled pins are the live left / ahead / right readings.
Movement is estimated: from the commands sent in Manual (calibrated speed and turn), and from the wheel speeds the
rover reports in Explore and Follow. There are no wheel encoders, so it drifts from reality over time.
The horizon, ground and sky are scenery. **Radar** switches to the flat view; the page remembers your choice.

The garden is painted in code when the page loads (`web/garden_art.js`): sky, sun, hills, trees, fence, flower bed,
lawn, six obstacles and the rover, all lit from the same side. Photo scenery is also supported: a version in
`web/missions.json` can point to an image folder (process images with `tools/scenery_assets.swift`).

Page versions (name at the top, scenery folder, optional comms delay) are listed in `web/missions.json`. With more
than one entry the page shows a picker under the header.

### Telemetry

![Telemetry panel: link, rover board, board health, sensors, motors](../web/ROVER1-Telemetry.png)

Tap **Telemetry** (next to the mission clock) for everything the boards report, updated 4 times a second:

- **Link:** connection, status messages per second, time since the last one, data in and out.
- **Rover board:** firmware version, mode, last event, speed and step settings.
- **Board health** (firmware 1.2.0 and later): chip temperature (approximate, ±10 °C), 5 V supply, main loop
  rate, free memory, uptime, clock, and why the chip last restarted. **Reset board** restarts the chip: tap it
  twice within 3 s. The motors stop and settings are kept.
- **Distance sensor, motors, line tracker:** live readings; motor power from −255 to 255 with estimated wheel speed.
- **Not measured:** battery voltage, motor current, board temperature, Bluetooth signal strength.
- **Data log:** the latest lines on screen; **Save log (CSV)** saves everything sent and received to the phone.

### Link-loss watchdog

If the rover hears nothing for 3 s (`watchdog` setting, 0 = off) while driving, exploring or following, it stops and
reports "Link lost, stopped". The page, `robo` (interactive) and `tools/robo_seq.py` send a heartbeat every second.
A one-shot `robo go` from the Mac therefore stops 3 s later, by design.

### Comms delay (optional, per version)

A version in `web/missions.json` can set `"delayMs"` (for example 1300 for the Earth–Moon radio link). The page then
shows a **Comms delay** switch: every command reaches the rover that much later and every reading comes back that much
later. STOP is delayed too, so give the rover room. The rover's own 15 cm forward check still acts instantly (it runs on
the rover). Off every time the page loads.

### Plain-English commands (optional)

![Plain-English box with Plan (open loop) and Goal (closed loop)](../web/ROVER1-Plan-Goal.png)

The box at the bottom ("Tell the rover what to do") sends your sentence to the offline model (Ollama on your own computer).
Nothing goes to the internet. It answers in about 2 seconds with a plan, shown as tags:

1. Type, for example, "explore for 20 seconds, then stop", "turn around", "follow me from further away".
2. Check the tags, then tap **Run**. The tag for the step that's running lights up.
3. **STOP** or any other button cancels the plan straight away.

- **Run plans right away** skips the Run tap. It stays off unless you switch it on.
- The model can only use the rover's own commands, plus waits. Anything else is rejected and nothing runs.
- It needs the computer running the offline model awake and online. If it isn't, the box is greyed out and the buttons still work.
- Turns are estimates: one turn step is about 45°, depending on the floor.

**Plan** (open loop) is the default: the model returns the whole list once and it runs without looking again.

**Goal** (closed loop; the switch above the box): type a goal instead, for example "explore without hitting anything".
The rover repeats three things, up to 20 times: looks around (sensor sweep), lets the model pick one move,
does that move. Each decision appears as a numbered line with the model's reason. STOP or Cancel ends it.
With the camera running, a goal can name something to find, for example "find a person" or "find the dog":
the rover turns on the spot to look around (the camera is fixed, so the whole rover turns), heads for the
object when it sees it, finishes the last 3 ft on the distance sensor and stops with "Found the …". Each line
leads with the move, with what the sensor and camera saw underneath. The step list scrolls on its own, and
while a plan or goal runs its **Stop** button (red) stops the rover.

### Desktop (wide screens)

On a computer screen at least 1180 px wide (Chrome on a Mac or PC with Bluetooth), the same page becomes a full
mission console: the camera large on the left with Sim and Radar beside it (all live at once), Plan/Goal with a
tall step list on the right, the drive pad, modes and speed under the views, and Telemetry always open as a side
panel. Keyboard: **arrow keys** step, **Space** or **Esc** = STOP (not while typing in the box). Chrome on the
computer needs the same "Insecure origins treated as secure" flag for the Pi's address. Only one device can be
connected to the rover at a time, so disconnect the phone first.

### Camera (optional)

An old Android phone fixed to the rover can act as its eye. It has its own battery and no wires to the rover.

1. On that phone, open `http://<pi-ip>:8088/eye.html` in Chrome and allow the camera.
2. Tap **Start**. The page goes full screen and the buttons hide after 5 s; tap the picture to bring them back.
   The camera button switches lenses, and the **1 s** button cycles how often it looks (1, 2 or 4 s). Both are
   remembered. Keep 1 s while driving.
3. The line at the top shows what is ahead and the move the model would make (red when blocked), with the
   picture count and answer time. The small framed picture in the corner is the one the model last analysed,
   with yellow boxes around the objects it recognised; the big picture stays live.
4. On the control phone, tap **Cam** in the view card at the top (next to Sim and Radar) to see the same view and corner picture. "Camera paused"
   means no new picture for a while.

What the camera does:
- **Veto:** if a recent picture shows the way blocked, a planned forward step does not run and
  the plan stops with "camera veto" and the reason. The buttons and STOP are never blocked.
- **Find:** in Goal mode, it tells the model where a named object is, so the rover can turn toward it.
- It never drives the rover. If the camera phone is off or paused, everything works as before, without the veto.
- Exact rules and numbers: interface document (EICD), section 10.4.

## 6. Tuning

Settings are saved on the rover and survive power-off. Change them from the Mac (section 8) or ask Claude
in plain words ("it turns too late", "slow it down"). Most useful settings:

| Setting | Raise it when… |
|---|---|
| `stop` | it gets too close before turning |
| `slow` | it brakes too late |
| `width` | it scrapes things passing by |
| `speed` | it's too slow (lower it if it bumps things) |
| `follow` | Follow me crowds you |
| `move` / `turnms` | step moves are too small |

`defaults` puts everything back. Default values, ranges and the full list: EICD, section 7.8.

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| **ELEGOO BT16 doesn't appear in the Pair list** | Battery on? Module plugged in and blinking? Another device connected (Mac `robo`, or the Pi)? Only one connection at a time. |
| Page says Chrome is **blocking Bluetooth because the page isn't secure** | The chrome://flags setting isn't active: check the exact address, Enabled, and tap Relaunch. |
| "Connect to nearby devices?" sends you to **App Info** | Allow Chrome's Nearby devices permission, turn Location on, fully close and reopen Chrome. |
| Bottom line says **bluetooth API=false** | You're not in Chrome, or the flag isn't active. |
| Page shows an old version | Reload; the server sends no-cache headers, so a reload gets the latest. |
| Wheels don't turn | Battery pack switch off or battery flat. USB alone can't drive the motors. |
| "Link lost" while it drives | You're out of range. Walk toward it; the page retries for about 15 s, then tap Connect. |
| It keeps bumping chair legs | Sensor limit. Raise `stop` / `width`, lower `speed`. Bumpers and IR sensors are planned. |
| Mac `robo` says "Bluetooth device is turned off" | macOS hasn't given Terminal Bluetooth permission: System Settings → Privacy & Security → Bluetooth. |

## 8. Mac control (`robo`)

You can drive and tune the rover from the Mac's Terminal app with the `robo` command. It talks to the
rover over Bluetooth, the same way the phone page does. Everything below can be copied and pasted.

To open Terminal: press **Cmd + Space**, type `Terminal`, press **Return**.

### One-time setup checks

Do these once. You only need to repeat them if something stops working.

**1. Give Terminal Bluetooth permission.**

1. Open **System Settings → Privacy & Security → Bluetooth**.
2. Make sure **Terminal** is in the list and switched **on**.
3. If Terminal isn't listed, run any `robo` command once (for example `robo status`). macOS asks
   "Terminal would like to use Bluetooth". Click **Allow**, then run the command again.

If you use another terminal app (such as iTerm), that app needs the permission instead.

**2. Check that the `robo` command is found.**

```
which robo
```

It should print `/Users/<you>/.local/bin/robo`. If it prints `robo not found`, use the full path
instead of `robo` in every command in this section:

```
~/Projects/Robotics/robo status
```

**3. Check that `robo`'s Python setup is there.**

`robo` runs `robo.py` with the Python inside `~/Projects/Robotics/.venv`. The only add-on it needs is
`bleak` (the Bluetooth library). Check it:

```
~/Projects/Robotics/.venv/bin/python -c "import bleak; print('bleak OK')"
```

If it prints `bleak OK`, you're done. If it says "no such file" or "No module named 'bleak'", rebuild it
(takes about a minute, needs internet):

```
cd ~/Projects/Robotics
rm -rf .venv
/usr/bin/python3 -m venv .venv
.venv/bin/pip install bleak
```

### Before you connect

1. **Switch the battery pack on.** The Bluetooth module's light should blink.
2. **Check the Bluetooth module is plugged in** on the rover (it comes off for firmware uploads).
3. **Disconnect the phone.** The rover accepts only **one Bluetooth connection at a time**. While the phone
   page is connected, the Mac can't see the rover at all. Close the rover page's Chrome tab on the phone,
   or turn the phone's Bluetooth off.
4. Stay within about 10 m of the rover.

### The first time you connect

Run:

```
robo status
```

The first time, `robo` searches for the rover (about 6 seconds) and remembers it:

```
Looking for the car (make sure its battery is on)...
Found: ELEGOO BT16  [XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX]
PAUSED left=300 ahead=300 right=300 floor=000 speed=130 last: starting
```

The rover's address is saved in `~/Projects/Robotics/.robo_device`. Next time `robo` goes straight to it,
so you only see the reply. If the saved rover isn't around, `robo` prints
`Saved car not found nearby, scanning again...` and searches again by itself.

Each `robo <command>` connects, sends the command, prints the replies for about 1.5 seconds
(3 seconds for `show`), then disconnects. Because of the link-loss watchdog, **a one-shot command that starts motion (`robo go`) stops about 3 seconds after
`robo` disconnects.** Use the phone page or interactive `robo` for longer runs.

### Everyday commands

Driving modes:

| Type | What it does | Reply |
|---|---|---|
| `robo go` | Explore on its own | `MODE EXPLORE` |
| `robo follow` | Follow me (keeps about 30 cm away) | `MODE FOLLOW` |
| `robo pause` | **Stop the wheels**, centre the sensor | `MODE PAUSED` |

One step at a time (the rover stops after each step):

| Type | What it does | Reply |
|---|---|---|
| `robo fwd` | Forward about 0.6 s | `OK step forward` |
| `robo back` | Back about 0.6 s | `OK step back` |
| `robo left` | Turn left about 45° | `OK step left` |
| `robo right` | Turn right about 45° | `OK step right` |

`fwd` won't drive if something is closer than 15 cm in front. The `status` line then ends in
`last: too close, won't drive forward`.

Speed:

| Type | What it does | Reply |
|---|---|---|
| `robo faster` | Top speed +10 (saved) | `OK speed = 140` |
| `robo slower` | Top speed −10 (saved) | `OK speed = 120` |

Seeing what the rover sees:

| Type | What it does |
|---|---|
| `robo status` | One status line (see below) |
| `robo watch` | Turns live status lines on (2 a second). Send `watch` again to turn them off. Best used in interactive mode (next part). |
| `robo help` | The rover lists its commands on one line |

The status line looks like this:

```
EXPLORE left=85 ahead=140 right=42 floor=000 speed=130 last: cruising
```

| Part | Meaning |
|---|---|
| `EXPLORE` | Mode: `EXPLORE`, `FOLLOW`, `MANUAL` (steps) or `PAUSED` |
| `left=85 ahead=140 right=42` | Distance in cm to the nearest thing on each side. `300` means nothing in range. |
| `floor=000` | Raw readings of the three floor sensors under the rover (left, middle, right) |
| `speed=130` | Top speed setting |
| `last: cruising` | What it last did: `cruising`, `following`, `looking for you`, `step done`, `paused by command`, `Blocked`, `Stuck`, and so on |

While paused the sensor doesn't sweep, so all three distances show `300`. Use `go` (or `follow`)
to see real distances.

The rover also sends lines on its own: `MODE ...` when the mode changes, and `Blocked` or `Stuck` when
it starts backing away from something.

### Changing settings

| Type | What it does | Reply |
|---|---|---|
| `robo show` | List every setting, with a short explanation | one line per setting, for example `  stop           32   cm: stop, back up and turn when this close ahead` |
| `robo stop` | Read one setting (here: the stop distance) | `stop = 32` |
| `robo stop 35` | Change a setting and save it on the rover | `OK stop = 35` |
| `robo defaults` | Put every setting back to the factory values | `OK settings back to defaults` |

Settings survive switching the rover off. If you ask for a value outside the allowed range, the rover
uses the nearest allowed value and the reply shows what it actually saved. The most useful settings are
in section 6; the full list with ranges is in the EICD, section 7.8.

> **Warning: `robo stop 35` does not stop the rover.** `stop` is a setting: the **distance** (in cm) at
> which the rover stops and turns away from an obstacle. To stop the rover, type **`robo pause`**.

### Several commands at once

Separate commands with `;` and **put the whole thing in quotes**:

```
robo "speed 120; stop 30"
```

Without the quotes, Terminal treats `;` itself and the second command never reaches the rover.

### Interactive mode

Interactive mode keeps the connection open, so you can type one command after another without
waiting for `robo` to reconnect each time. It's the best way to use `watch`.

1. Start it by typing `robo` on its own:
   ```
   robo
   ```
2. You see:
   ```
   Connected. Type commands (help, show, stop 30, pause, go, status, watch). Ctrl+C to quit.
   robo>
   ```
3. Type a command **without** the word `robo` and press **Return**:
   ```
   robo> status
   PAUSED left=300 ahead=300 right=300 floor=000 speed=130 last: starting
   robo> go
   MODE EXPLORE
   robo> watch
   OK watch on
   ```
   Replies may print over the `robo>` prompt while `watch` is on. That's normal: keep typing and press
   Return.
4. To leave, type **`quit`** (or `exit`) and press **Return**. This closes the Bluetooth connection
   cleanly.

Tips:

- Before you quit, type `watch off` to turn live lines off. If the rover is moving when you leave, it stops
  by itself about 3 seconds later (link-loss watchdog).
- The banner says Ctrl+C to quit. Ctrl+C works, but `robo` only finishes closing after you press
  **Return** once more. Typing `quit` is simpler.
- Don't press Ctrl+D: it ends `robo` with an error message instead of closing cleanly.

### Without Bluetooth: USB cable

Use this if Bluetooth won't work. The same commands work over the USB cable.

1. **Switch the battery pack off.**
2. **Pull the Bluetooth module off** its connector. It shares the board's serial pins with USB, so
   USB doesn't work while it's plugged in.
3. Plug the Mac into the UNO's **square USB-B port**.
4. Check the port name:
   ```
   ls /dev/cu.usbmodem*
   ```
   It's normally `/dev/cu.usbmodem00001`. If you see a different name, use that name in the next step.
   If you see `no matches found`, the cable isn't connected (or it's a charge-only cable).
5. Open the serial monitor:
   ```
   ~/.local/bin/arduino-cli monitor -p /dev/cu.usbmodem00001 -c baudrate=9600
   ```
   Opening the port restarts the board, so after a second the rover prints
   `Robo car ready. Commands: go, follow, pause, fwd/back/left/right, status.` It starts paused.
6. Type a command (without `robo`) and press **Return**, for example `status` or `show`. The replies
   are the same as over Bluetooth, but `show` prints plain `name=value` lines without explanations.
7. To quit, press **Ctrl+C**.

The USB cable only powers the board and sensors. **The wheels need the battery pack switched on.**
If you switch it on while on the cable, lift the rover or hold it first: a `go` or `fwd` will drive it
off the desk.

When you're done: battery off, unplug USB, plug the Bluetooth module back in, battery on.

### Troubleshooting (Terminal)

| What you see | What to do |
|---|---|
| `Bluetooth device is turned off` | Turn the Mac's Bluetooth on (Control Centre → Bluetooth). If it's already on, Terminal is probably waiting for permission: check System Settings → Privacy & Security → Bluetooth, switch **Terminal** on, and run the command again. |
| `BLE is not authorized - check macOS privacy settings` | Terminal was refused Bluetooth. System Settings → Privacy & Security → Bluetooth → switch **Terminal** on. Quit and reopen Terminal. |
| `Couldn't find the car. Run 'robo scan' to see what's nearby.` | Battery on? Bluetooth module plugged in and blinking? Phone disconnected (close the Chrome tab or turn the phone's Bluetooth off)? Then run `robo scan`: it lists nearby Bluetooth devices, strongest first. The rover shows as `ELEGOO BT16`. If it's not in the list, the rover isn't advertising: switch the battery off and on. |
| An error ending in `TimeoutError` | The rover was found but didn't accept the connection. Usually the phone grabbed it first, or the rover is at the edge of range. Disconnect the phone, move closer, try again. |
| `robo` connects to the wrong thing, or keeps saying `Saved car not found nearby` | The saved address is stale or belongs to another device. Delete it and let `robo` search again: `rm ~/Projects/Robotics/.robo_device` then `robo status`. |
| `Connected, but couldn't find the car's serial channel.` | `robo` connected to something that isn't the rover. Delete `.robo_device` as above and try again. |
| Command runs but **nothing is printed** | The rover didn't answer within 1.5 s. Try `robo status` again. If it stays silent, check that the rover is running the robo_car firmware (section 9) and that the saved address is the rover (delete `.robo_device`). |
| `? unknown: <word>  (type help)` | Typo or unknown command. Run `robo help` for the list. |
| Live status lines keep appearing | `watch` is still on. Send `robo watch` (or `watch` in interactive mode) to turn it off. |
| Ctrl+C in interactive mode seems stuck | Press **Return** once. |
| `robo: command not found` | Use `~/Projects/Robotics/robo` instead (see setup check 2). |
| USB: `Port busy` / `Resource busy`, or the monitor won't open | Another program has the port: close the Arduino IDE, any other Terminal window running `arduino-cli monitor`, or an upload in progress. Then try again. |
| USB: no replies, or garbled text | Bluetooth module still plugged in (pull it off), or the baud rate is wrong (it must be `baudrate=9600`). |
| USB: wheels don't move | The battery pack is off. USB alone can't drive the motors. |

### Cheat sheet

Copy only the command on the left, not the note on the right.

```
BLUETOOTH  (phone disconnected, battery on)
robo status                  what it sees now
robo go                      explore
robo follow                  follow me
robo pause                   STOP the car
robo fwd                     one step forward; also back, left, right
robo faster                  top speed +10; also slower
robo show                    all settings
robo stop 35                 set the stop DISTANCE to 35 cm, does NOT stop the car
robo defaults                reset all settings
robo "speed 120; stop 30"    several commands at once, quotes needed
robo                         interactive mode, type quit to leave
robo scan                    list nearby Bluetooth devices

USB CABLE  (Bluetooth module off)
ls /dev/cu.usbmodem*
~/.local/bin/arduino-cli monitor -p /dev/cu.usbmodem00001 -c baudrate=9600
                             type commands without robo, Ctrl+C to quit
```

## 9. Firmware

- Source: `sketches/robo_car/robo_car.ino` (Arduino C++). Older sketches in `sketches/` are earlier
  experiments and tests kept for reference.
- Tool: `~/.local/bin/arduino-cli` (official Apple Silicon build; Homebrew's version doesn't work on this Mac).

### Updating the firmware

1. **Switch the battery off** (so the wheels can't move when the board restarts).
2. **Pull the Bluetooth module off** its connector. Uploads fail with it attached.
3. Plug the Mac into the UNO's **square USB-B port**.
4. Upload:
   ```
   cd ~/Projects/Robotics
   arduino-cli compile --fqbn arduino:avr:uno sketches/robo_car
   arduino-cli upload -p /dev/cu.usbmodem00001 --fqbn arduino:avr:uno sketches/robo_car
   ```
5. Plug the Bluetooth module back in, unplug USB, switch the battery on.

Settings survive uploads unless the settings layout changed (then they reset to defaults once).

## 10. Software

| Piece | Where | Update |
|---|---|---|
| Phone page | `web/index.html` → served by the server Pi (`robocar-web.service`, port 8088, fixed IP YOUR-PI-IP) | `scp web/index.html YOUR_USER@YOUR-PI:projects/robocar/web/` then reload the phone |
| Page server | `pi/serve_nocache.py` on the Pi | `sudo systemctl restart robocar-web.service` |
| Mac CLI | `robo`, `robo.py`, `.venv` (bleak) | Edit `robo.py` |

The page server only serves this one folder on the home network. Your own addresses go in
`pi/robocar.env` (copy `pi/robocar.env.example`); that file is never committed.

## 11. Safety

- Test new firmware or settings with the **wheels off the ground** first.
- Keep it away from stairs, pets' water bowls and cables.
- Switch the pack off when you're done, and before plugging or unplugging modules.
- Don't leave the pack charging unattended.
