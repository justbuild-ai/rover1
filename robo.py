"""Talk to the robot car over Bluetooth.

  robo                  interactive mode: type commands, Ctrl+C to quit
  robo stop 30          send one command and print the reply
  robo show             list settings with explanations
  robo scan             list nearby Bluetooth devices (to find the car)
"""
import asyncio
import re
import sys
from pathlib import Path

from bleak import BleakClient, BleakScanner

HERE = Path(__file__).resolve().parent
DEVICE_FILE = HERE / ".robo_device"
UART_CHAR = "0000ffe1-0000-1000-8000-00805f9b34fb"   # usual BLE serial characteristic
NAME_HINT = re.compile(r"elegoo|hc-0|bt0|bt1|jdy|mlt|ble|bt16", re.I)

HELP = {
    "speed": "top speed in open space (60-255)",
    "minspeed": "slowest creep near obstacles (60-255)",
    "slow": "cm: start slowing down when something is this close ahead",
    "steer": "cm: curve away from things this close at the sides",
    "stop": "cm: stop, back up and turn when this close ahead",
    "clear": "cm: when spinning, stop once this much space ahead",
    "gain": "how hard it curves away, x10 (20 = 2.0)",
    "turn": "speed when spinning in place",
    "backup": "ms reversing before a turn",
    "sweepmin": "radar right edge, degrees (90 = straight ahead)",
    "sweepmax": "radar left edge, degrees",
    "sweepstep": "degrees per radar step",
    "stepms": "ms per radar step (higher = slower sweep)",
    "width": "cm: half the car's width plus margin",
    "stuck": "ms with nothing changing before it decides it's stuck",
}


def pretty(line: str) -> str:
    m = re.match(r"^(\w+)=(-?\d+)$", line)
    if m and m.group(1) in HELP:
        return f"  {m.group(1):<10} {m.group(2):>6}   {HELP[m.group(1)]}"
    return line


async def find_car():
    if DEVICE_FILE.exists():
        addr = DEVICE_FILE.read_text().strip()
        dev = await BleakScanner.find_device_by_address(addr, timeout=6)
        if dev:
            return dev
        print("Saved car not found nearby, scanning again...")
    print("Looking for the car (make sure its battery is on)...")
    found = await BleakScanner.discover(timeout=6, return_adv=True)
    candidates = []
    for dev, adv in found.values():
        uuids = [u.lower() for u in adv.service_uuids]
        name = dev.name or adv.local_name or ""
        if any("ffe0" in u for u in uuids) or NAME_HINT.search(name):
            candidates.append((adv.rssi, dev, name))
    if not candidates:
        print("Couldn't find the car. Run 'robo scan' to see what's nearby.")
        sys.exit(1)
    candidates.sort(key=lambda c: -c[0])
    _, dev, name = candidates[0]
    print(f"Found: {name or '(no name)'}  [{dev.address}]")
    DEVICE_FILE.write_text(dev.address)
    return dev


def pick_chars(client):
    """Return (notify_char, write_char). Some modules (ELEGOO BT16) use FFE1 to
    send and FFE2 to receive; others (HC-08) use FFE1 for both."""
    notify = write = None
    for svc in client.services:
        for ch in svc.characteristics:
            p = ch.properties
            if "notify" in p and (notify is None or ch.uuid.lower() == UART_CHAR):
                notify = ch
            if ("write-without-response" in p or "write" in p) and write is None:
                write = ch
    if not notify or not write:
        raise RuntimeError("Connected, but couldn't find the car's serial channel.")
    return notify, write


class Car:
    def __init__(self):
        self.buf = ""
        self.lines = asyncio.Queue()

    def on_data(self, _, data: bytearray):
        self.buf += data.decode(errors="replace")
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            line = line.strip()
            if line:
                self.lines.put_nowait(line)

    async def send(self, client, ch, text: str):
        data = (text.strip() + "\n").encode()
        for i in range(0, len(data), 20):   # BLE packets are small
            await client.write_gatt_char(ch, data[i:i + 20],
                                         response="write-without-response" not in ch.properties)
            await asyncio.sleep(0.02)

    async def drain(self, seconds: float):
        end = asyncio.get_event_loop().time() + seconds
        while True:
            left = end - asyncio.get_event_loop().time()
            if left <= 0:
                return
            try:
                line = await asyncio.wait_for(self.lines.get(), timeout=left)
                print(pretty(line), flush=True)
            except asyncio.TimeoutError:
                return


async def scan():
    found = await BleakScanner.discover(timeout=8, return_adv=True)
    for dev, adv in sorted(found.values(), key=lambda x: -x[1].rssi):
        name = dev.name or adv.local_name or "(no name)"
        print(f"{adv.rssi:>5} dBm  {name:<25} {dev.address}  {' '.join(adv.service_uuids)}")


async def main(args):
    if args and args[0] == "scan":
        return await scan()
    dev = await find_car()
    car = Car()
    async with BleakClient(dev) as client:
        rx, ch = pick_chars(client)
        await client.start_notify(rx, car.on_data)
        if args:
            cmd = " ".join(args)
            await car.send(client, ch, cmd)
            await car.drain(3.0 if cmd.startswith("show") else 1.5)
            return
        print("Connected. Type commands (help, show, stop 30, pause, go, status, watch). Ctrl+C to quit.")
        loop = asyncio.get_event_loop()
        printer = asyncio.ensure_future(printer_task(car))

        async def heartbeat():   # keeps the car's link-loss watchdog happy while this session is open
            while True:
                await asyncio.sleep(1)
                await car.send(client, ch, "hb")
        beat = asyncio.ensure_future(heartbeat())
        try:
            while True:
                cmd = await loop.run_in_executor(None, input, "robo> ")
                if cmd.strip() in ("quit", "exit"):
                    break
                if cmd.strip():
                    await car.send(client, ch, cmd)
                    await asyncio.sleep(0.3)
        finally:
            printer.cancel()
            beat.cancel()


async def printer_task(car):
    while True:
        line = await car.lines.get()
        print("\r" + pretty(line), flush=True)


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print()
