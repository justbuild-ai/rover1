# Credits and trademarks

This project is an independent learning prototype. It is not affiliated with, sponsored or endorsed by any of
the companies below. All product names and trademarks belong to their owners.
This project's own code, docs and art are MIT licensed (see `LICENSE`); the parts listed below keep their makers' terms.

## Hardware

| Part | Made by | Notes |
|---|---|---|
| Smart Robot Car Kit V3.0 Plus (chassis, motors, wheels, battery pack) | **ELEGOO** | Kit manuals and tutorials: elegoo.com |
| Smart Car Shield V3.0 Plus | **ELEGOO** | Our wiring and pin notes follow ELEGOO's published shield documentation |
| UNO R3 board (ELEGOO version) | **ELEGOO**, based on the **Arduino** UNO R3 open hardware design | Arduino UNO reference design files: arduino.cc (CC BY-SA) |
| BT16 Bluetooth LE module | Supplied by **ELEGOO** with the kit | |
| L298N dual H-bridge motor driver | Driver chip by **STMicroelectronics** (L298) | |
| HC-SR04 ultrasonic distance sensor | Common module design, supplied by **ELEGOO** | |
| SG90 micro servo | Design by **TowerPro**, supplied by **ELEGOO** | |
| Line tracking module | Supplied by **ELEGOO** | |

ELEGOO's manuals, datasheets and board images are not included here; download them from ELEGOO.

## Software and tools

| What | By | Used for |
|---|---|---|
| Arduino core, Servo library, arduino-cli | **Arduino** | Building and uploading the firmware |
| KiCad | **KiCad project** | Reference schematic and board files |
| Ollama | **Ollama** | Running the offline language model |
| Gemma models | **Google** | The offline model for plain-English commands |
| bleak | **bleak contributors** | Bluetooth LE from the Mac (`robo.py`) |
| Web Bluetooth | **W3C Web Bluetooth Community Group**, Google Chrome | Driving the rover from the phone |
| Archivo typeface | **Omnibus-Type** (Google Fonts) | The phone page's lettering |

The garden scenery is painted in code in this repository (`web/garden_art.js`).
