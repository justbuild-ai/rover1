"""Generate the ROBO-1 reference schematic (KiCad 10) from the verified pin map.
Run on the Mac Mini: python3 make_robo_sch.py <out_dir>"""
import sys, uuid, copy, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse, dump, find, Sym
LIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/'
NAME = 'robo-car-reference'
OUT = sys.argv[1]
ROOT = str(uuid.uuid4())
U = lambda: str(uuid.uuid4())
S = Sym

_libcache, lib_symbols, pins_of = {}, {}, {}
def libsym(lib, name):
    key = f'{lib}:{name}'
    if key in lib_symbols: return key
    if lib not in _libcache: _libcache[lib] = parse(open(LIB + lib + '.kicad_sym').read())
    sym = copy.deepcopy([s for s in find(_libcache[lib], 'symbol') if s[1] == name][0])
    assert not find(sym, 'extends'), key
    sym[1] = key
    lib_symbols[key] = sym
    pins = {}
    for sub in find(sym, 'symbol'):
        for p in find(sub, 'pin'):
            at = find(p, 'at')[0]
            pins[find(p, 'number')[0][1]] = (float(at[1]), float(at[2]), int(float(at[3])))
    pins_of[key] = pins
    return key

items = []          # top-level schematic items
pwr_n = [0]
def font(size=1.27, **kw):
    e = [S('effects'), [S('font'), [S('size'), size, size]]]
    if kw.get('justify'): e.append([S('justify')] + [S(j) for j in kw['justify'].split()])
    if kw.get('hide'): e.append([S('hide'), S('yes')])
    return e
def prop(k, v, x, y, hide=False, size=1.27, ang=0, justify=None):
    return [S('property'), k, v, [S('at'), x, y, ang], font(size, hide=hide, justify=justify)]

def place(lib, name, ref, value, x, y, rot=0, ref_at=None, val_at=None, extra=None, val_ang=0, ref_just=None):
    key = libsym(lib, name)
    power = ref.startswith('#')
    ra = ref_at or (x, y - 3)
    va = val_at or (x, y + 3)
    e = [S('symbol'), [S('lib_id'), key], [S('at'), x, y, rot], [S('unit'), 1],
         [S('exclude_from_sim'), S('no')], [S('in_bom'), S('no' if power else 'yes')],
         [S('on_board'), S('no' if power else 'yes')], [S('dnp'), S('no')], [S('uuid'), U()],
         prop('Reference', ref, *ra, hide=power, justify=ref_just), prop('Value', value, *va, ang=val_ang, justify=ref_just),
         prop('Footprint', '', x, y, hide=True), prop('Datasheet', '', x, y, hide=True)]
    for k, v in (extra or {}).items(): e.append(prop(k, v, x, y, hide=True))
    for num in pins_of[key]: e.append([S('pin'), num, [S('uuid'), U()]])
    e.append([S('instances'), [S('project'), NAME, [S('path'), '/' + ROOT, [S('reference'), ref], [S('unit'), 1]]]])
    items.append(e)
    return key

import math
def pin_xy(key, X, Y, num, rot=0):
    px, py, pa = pins_of[key][num]
    c, s_ = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
    px, py = px * c - py * s_, px * s_ + py * c
    return round(X + px, 2), round(Y - py, 2), (pa + 180 + rot) % 360   # outward direction

def label(text, x, y, ang):
    just = {0: 'left bottom', 90: 'left bottom', 180: 'right bottom', 270: 'right bottom'}[ang]
    items.append([S('label'), text, [S('at'), x, y, ang], font(1.27, justify=just), [S('uuid'), U()]])
def wire(x1, y1, x2, y2):
    items.append([S('wire'), [S('pts'), [S('xy'), x1, y1], [S('xy'), x2, y2]],
                  [S('stroke'), [S('width'), 0], [S('type'), S('default')]], [S('uuid'), U()]])
def nc(x, y): items.append([S('no_connect'), [S('at'), x, y], [S('uuid'), U()]])
def text(t, x, y, size=1.27):
    items.append([S('text'), t, [S('exclude_from_sim'), S('no')], [S('at'), x, y, 0],
                  font(size, justify='left top'), [S('uuid'), U()]])

# power symbol whose graphic points along `out` (outward pin direction)
def power(net, x, y, out):
    pwr_n[0] += 1
    up = net != 'GND'
    natural = 90 if up else 270                       # direction the symbol's graphic points at rot 0
    rot = (out - natural) % 360
    off = {90: (0, -4.2), 270: (0, 4.6), 180: (-6.35, 0), 0: (6.35, 0)}[out]
    jus = None
    place('power', net if net != 'PWR_FLAG' else 'PWR_FLAG', f'#PWR0{pwr_n[0]:02d}' if net != 'PWR_FLAG' else f'#FLG0{pwr_n[0]:02d}',
          net, x, y, rot, val_at=(x + off[0], y + off[1]), val_ang=90 if rot in (90, 270) else 0)

def connect(key, X, Y, num, net):
    x, y, out = pin_xy(key, X, Y, num)
    if net is None: nc(x, y)
    elif net in ('+5V', 'GND', '+BATT'):
        if out in (0, 180):          # side pin: short stub so the power name clears the labels of nearby pins
            x2 = x + (12.7 if out == 0 else -12.7); wire(x, y, x2, y); power(net, x2, y, out)
        else: power(net, x, y, out)
    else: label(net, x, y, out)
    return x, y

# ------------------------------------------------------------------ layout (A3, mm)
# Power: battery -> pack switch -> +BATT
bx, by = 40.64, 63.5
k = place('Device', 'Battery', 'BT1', '2S Li-ion 7.4 V 4000 mAh', bx, by, ref_at=(bx + 3.81, by - 1.27), val_at=(bx + 3.81, by + 1.27))
for i in range(len(items[-1])):
    if isinstance(items[-1][i], list) and items[-1][i][:2] == [S('property'), 'Reference']: items[-1][i] = prop('Reference', 'BT1', bx + 3.81, by - 1.27, justify='left')
    if isinstance(items[-1][i], list) and items[-1][i][:2] == [S('property'), 'Value']: items[-1][i] = prop('Value', '2S Li-ion 7.4 V 4000 mAh', bx + 3.81, by + 1.27, justify='left')
bt_p = pin_xy(k, bx, by, '1'); bt_n = pin_xy(k, bx, by, '2')
sx, sy = 53.34, 50.8
ks = place('Switch', 'SW_SPST', 'SW1', 'Pack switch', sx, sy, ref_at=(sx, sy + 3.81), val_at=(sx, sy + 6.35))
swa = pin_xy(ks, sx, sy, '1'); swb = pin_xy(ks, sx, sy, '2')
wire(bt_p[0], bt_p[1], bt_p[0], swa[1]); wire(bt_p[0], swa[1], swa[0], swa[1])
ddx = swb[0] + 6.35
kdd = place('Device', 'D', 'D1', 'M7', ddx, swb[1], 180, ref_at=(ddx - 1.27, swb[1] - 3.81), val_at=(ddx + 2.54, swb[1] - 3.81))
da = pin_xy(kdd, ddx, swb[1], '2', 180); dk = pin_xy(kdd, ddx, swb[1], '1', 180)
wire(swb[0], swb[1], da[0], da[1])
wire(dk[0], dk[1], dk[0] + 5.08, dk[1]); wire(dk[0] + 5.08, dk[1], dk[0] + 15.24, dk[1])
power('PWR_FLAG', dk[0] + 5.08, dk[1], 90)
power('+BATT', dk[0] + 15.24, dk[1], 90)
power('GND', bt_n[0], bt_n[1], 270)
wire(bt_n[0], bt_n[1], bt_n[0] - 10.16, bt_n[1]); power('PWR_FLAG', bt_n[0] - 10.16, bt_n[1], 90)
text('Power (ELEGOO shield schematic): battery -> shield POWER_IN -> diode D1 -> Vin rail\n(+BATT here) -> UNO VIN and L298N_POWER. +5V comes from the UNO regulator.\nUSB from the Mac powers the 5 V side only (no motors).', 30.48, 100.33)

# Motor driver
dx, dy = 106.68, 63.5
kd = place('Driver_Motor', 'L298HN', 'U1', 'L298N (driver module)', dx, dy, ref_at=(dx + 10.16, dy + 20.32), val_at=(dx + 10.16, dy + 22.86), ref_just='left')
for num, net in {'5': 'L_IN1', '7': 'L_IN2', '6': 'L_EN', '10': 'R_IN3', '12': 'R_IN4', '11': 'R_EN',
                 '2': 'MOT_L_A', '3': 'MOT_L_B', '13': 'MOT_R_A', '14': 'MOT_R_B',
                 '9': '+5V', '8': 'GND'}.items():
    connect(kd, dx, dy, num, net)
v = pin_xy(kd, dx, dy, '4'); wire(v[0], v[1], v[0], v[1] - 2.54); wire(v[0], v[1] - 2.54, v[0] + 10.16, v[1] - 2.54); power('+BATT', v[0] + 10.16, v[1] - 2.54, 90)
a = pin_xy(kd, dx, dy, '1'); b = pin_xy(kd, dx, dy, '15'); g = pin_xy(kd, dx, dy, '8')
wire(a[0], a[1], b[0], b[1]); wire(b[0], b[1], g[0], g[1])
text('Module board adds flyback diodes and a 5 V regulator (not drawn).\nSENSE_A/B tied to GND on the module.', 86.36, 92.71)

def module(lib, name, ref, value, x, y, nets, pinnames):
    km = place(lib, name, ref, value, x, y, ref_at=(x + 5.08, y - 1.27), val_at=(x + 5.08, y + 1.27), ref_just='left')
    for num, net in nets.items(): connect(km, x, y, num, net)
    return km

# Shield connectors to the L298N module (shield schematic P1 and POWER-L298N)
module('Connector_Generic', 'Conn_01x06', 'J5', 'Shield L298N_CONTROL (P1)', 60.96, 119.38,
       {'1': 'L_EN', '2': 'L_IN1', '3': 'L_IN2', '4': 'R_IN3', '5': 'R_IN4', '6': 'R_EN'}, None)
text('P1: 1 D5  2 D7  3 D8  4 D9  5 D11  6 D6', 66.04, 121.92)
module('Connector_Generic', 'Conn_01x02', 'J6', 'Shield L298N_POWER', 60.96, 144.78,
       {'1': '+BATT', '2': 'GND'}, None)
text('1 Vin  2 GND, to the L298N 12 V input', 66.04, 147.32)

# Motors: two per side in parallel
for i, (ref, side, mx) in enumerate([('M1', 'L', 142.24), ('M2', 'L', 165.1), ('M3', 'R', 190.5), ('M4', 'R', 213.36)]):
    my = 60.96
    pos = {'M1': 'left front', 'M2': 'left rear', 'M3': 'right front', 'M4': 'right rear'}[ref]
    km = place('Motor', 'Motor_DC', ref, f'{pos} 1:48', mx, my, ref_at=(mx + 5.08, my - 1.27), val_at=(mx + 5.08, my + 1.27))
    for it in range(len(items[-1])):
        e = items[-1][it]
        if isinstance(e, list) and e[:2] == [S('property'), 'Reference']: items[-1][it] = prop('Reference', ref, mx + 5.08, my - 1.27, justify='left')
        if isinstance(e, list) and e[:2] == [S('property'), 'Value']: items[-1][it] = prop('Value', pos, mx + 5.08, my + 1.27, justify='left')
    connect(km, mx, my, '1', f'MOT_{side}_A'); connect(km, mx, my, '2', f'MOT_{side}_B')
text('Right side is wired reversed: forward = IN3 LOW, IN4 HIGH.\nLeft forward = IN1 HIGH, IN2 LOW. Tank steering.', 139.7, 78.74)

# Arduino
ax, ay = 147.32, 162.56
ka = place('MCU_Module', 'Arduino_UNO_R3', 'A1', 'ELEGOO UNO R3', ax, ay, ref_at=(ax + 8.89, ay + 29.21), val_at=(ax + 8.89, ay + 31.75), ref_just='left')
amap = {'15': 'BT_TXD', '16': 'BT_RXD', '17': 'LINE_L', '18': 'SERVO_PWM', '19': 'LINE_M',
        '20': 'L_EN', '21': 'R_EN', '22': 'L_IN1', '23': 'L_IN2', '24': 'R_IN3', '25': 'LINE_R',
        '26': 'R_IN4', '27': 'IR_OUT', '28': None,
        '13': 'US_ECHO', '14': 'US_TRIG', '31': 'US_ECHO', '32': 'US_TRIG',
        '9': None, '10': None, '11': None, '12': None, '2': None, '3': None, '30': None, '1': None,
        '4': None, '5': '+5V', '8': '+BATT'}
for num, net in amap.items(): connect(ka, ax, ay, num, net)
g1 = pin_xy(ka, ax, ay, '29'); g2 = pin_xy(ka, ax, ay, '6'); g3 = pin_xy(ka, ax, ay, '7')
wire(g1[0], g1[1], g2[0], g2[1]); wire(g2[0], g2[1], g3[0], g3[1]); power('GND', g2[0], g2[1], 270)
text('D0/D1 are shared with the USB-serial chip:\nremove the BLE module before uploading firmware.\nD13 = on-board LED. A0-A3 spare (planned IR obstacle\nsensors and bumpers). A4/A5 also appear on the SDA/SCL header.', 172.72, 137.16)

# Sensor / module connectors (right column)
cx = 279.4
module('Connector_Generic', 'Conn_01x04', 'J1', 'HC-SR04 ultrasonic (on servo)', cx, 40.64,
       {'1': '+5V', '2': 'US_TRIG', '3': 'US_ECHO', '4': 'GND'}, None)
text('Shield P17: 1 +5V  2 A5 TRIG\n3 A4 ECHO  4 GND', cx + 5.08, 43.18)
km5 = place('Motor', 'Motor_Servo', 'M5', 'SG90-class servo (sensor neck)', cx + 2.54, 71.12, ref_at=(cx + 10.16, 69.85), val_at=(cx + 10.16, 72.39), ref_just='left')
connect(km5, cx + 2.54, 71.12, '1', 'SERVO_PWM'); connect(km5, cx + 2.54, 71.12, '2', '+5V'); connect(km5, cx + 2.54, 71.12, '3', 'GND')
module('Connector_Generic', 'Conn_01x04', 'J2', 'BLE module ELEGOO BT16', cx, 101.6,
       {'1': 'BT_RXD', '2': 'BT_TXD', '3': 'GND', '4': '+5V'}, None)
text('Shield P18: 1 D1/TX (silk TXD)  2 D0/RX (silk RXD)\n3 GND  4 +5V. Silk names the UNO side.\nUART 9600 8N1, BLE service FFE0', cx + 5.08, 104.14)
module('Connector_Generic', 'Conn_01x05', 'J3', 'Line tracker, 3 x IR facing down', cx, 132.08,
       {'1': 'LINE_L', '2': 'LINE_M', '3': 'LINE_R', '4': '+5V', '5': 'GND'}, None)
text('Shield P7: 1 D2  2 D4  3 D10  4 +5V  5 GND', cx + 5.08, 134.62)
module('Connector_Generic', 'Conn_01x03', 'J4', 'IR receiver (unused)', cx, 165.1,
       {'1': 'IR_OUT', '2': 'GND', '3': '+5V'}, None)
text('1 OUT  2 GND  3 VCC. Servo noise corrupts it,\nso the firmware ignores IR.\nSoldered on the shield.', cx + 5.08, 167.64)

text('ROBO-1 reference schematic: interconnect of the ELEGOO Smart Robot Car Kit 3.0 Plus as built.\n'
     'Arduino pin assignments verified on the car 2026-12-04/05. Off-shield module internals are not drawn.\n'
     'Connector pin orders and the power path follow the ELEGOO Smart Car Shield V3.0 schematic (SmartCar-V3.01, 2018-01-31).', 30.48, 228.6, 1.5)

# ------------------------------------------------------------------ write
sch = [S('kicad_sch'), [S('version'), 20260101], [S('generator'), 'eeschema'], [S('generator_version'), '10.0'],
       [S('uuid'), ROOT], [S('paper'), 'A3'],
       [S('title_block'), [S('title'), 'ROBO-1 robot car: reference schematic'], [S('date'), '2026-12-05'],
        [S('rev'), 'A'], [S('comment'), 1, 'ELEGOO Smart Robot Car Kit 3.0 Plus, custom firmware robo_car'],
        [S('comment'), 2, 'Generated from the verified pin map; see docs/RoboCar-EICD.md']],
       [S('lib_symbols')] + list(lib_symbols.values())] + items + \
      [[S('sheet_instances'), [S('path'), '/', [S('page'), '1']]], [S('embedded_fonts'), S('no')]]
os.makedirs(OUT, exist_ok=True)
open(f'{OUT}/{NAME}.kicad_sch', 'w').write(dump(sch) + '\n')
json.dump({"meta": {"filename": f"{NAME}.kicad_pro", "version": 3}, "sheets": [[ROOT, "Root"]]},
          open(f'{OUT}/{NAME}.kicad_pro', 'w'), indent=2)
print('wrote', OUT)
