# ROVER1 board files

KiCad 10 boards for the rover, in `kicad/`. Folder names read **board, maker, which one**.

| Folder | What it is | Status | Where the data comes from |
|---|---|---|---|
| `shield-v3-elegoo-car/` | The shield on the rover (ELEGOO Smart Car Shield V3.0) | Parts and connections done; **no traces** | Positions measured from ELEGOO's layout image; connections from ELEGOO's schematic (`docs/vendor-elegoo/ELEGOO Smart Car Shield V3.0 Plus.pdf`) |
| `uno-r3-arduino-official/` | **Stand-in** for the UNO: Arduino's own UNO R3 | Complete, with Gerbers | Arduino's official design files (`arduino_Uno_Rev3-02-TH.zip`) |
| `uno-r3-elegoo-car/` | The UNO actually on the rover (ELEGOO UNO R3) | **Skeleton**: outline, headers, holes | Uno-standard positions; parts and traces need bare-board photos |
| `robo-car-reference/` | Whole-car reference schematic (not a board) | Done | Firmware pin map + ELEGOO schematic |

## Stand-in vs. the rover's UNO

| | `uno-r3-arduino-official` | `uno-r3-elegoo-car` |
|---|---|---|
| Main chip | Through-hole ATmega328P in a socket | Surface-mount ATmega328P |
| USB chip | ATmega16U2 | Holtek HT42B534 |
| Size, header pins, holes | Same | Same |
| Use it for | Anything that only needs the UNO's shape and pin positions | The real board, once traced |

## Which files are generated

Edit the script, not the board, then regenerate on a computer with KiCad 10 (`cd kicad`):

- `python3 tools/make_shield_pcb.py shield-v3-elegoo-car`
- `python3 tools/make_uno_elegoo_pcb.py uno-r3-elegoo-car`
- `python3 tools/make_robo_sch.py robo-car-reference`

## Still needed to finish

- Shield and ELEGOO UNO: photos of both sides of each bare board (straight down, light from one low side), then a few beep tests.
- L298N and BT16 modules: same kind of photos, if those boards are wanted too.
