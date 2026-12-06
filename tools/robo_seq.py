"""Run a timed sequence of car commands over one Bluetooth connection (for smoke tests and calibration).

  .venv/bin/python tools/robo_seq.py "scan; sleep 2; move 1000; fwd; sleep 1.5; scan; sleep 2"

Items are separated by ';'. "sleep N" waits N seconds (car replies keep printing). Every line the car
sends is printed with the time since start. Needs the phone page disconnected (one client at a time).
"""
import asyncio, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bleak import BleakClient
import robo


async def main(seq):
    dev = await robo.find_car()
    car, t0 = robo.Car(), time.time()
    async with BleakClient(dev) as client:
        rx, ch = robo.pick_chars(client)
        await client.start_notify(rx, car.on_data)

        async def printer():
            while True:
                line = await car.lines.get()
                print(f"{time.time() - t0:6.2f}  {line}", flush=True)
        p = asyncio.ensure_future(printer())

        async def heartbeat():   # the car stops itself after `watchdog` s of silence
            while True:
                await asyncio.sleep(1)
                await car.send(client, ch, "hb")
        hb = asyncio.ensure_future(heartbeat())
        await asyncio.sleep(0.5)
        for item in [s.strip() for s in seq.split(";") if s.strip()]:
            if item.startswith("sleep "):
                await asyncio.sleep(float(item.split()[1]))
            else:
                print(f"{time.time() - t0:6.2f}  >> {item}", flush=True)
                await car.send(client, ch, item)
                await asyncio.sleep(0.25)
        await asyncio.sleep(0.8)
        p.cancel()
        hb.cancel()

asyncio.run(main(" ".join(sys.argv[1:])))
