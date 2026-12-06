"""ELEGOO Smart Car Shield V3.0: KiCad board rebuilt from ELEGOO's published files.
Part positions: measured from ELEGOO's 'PCB Layout' image (pad detector), fitted to the
Arduino Uno header positions of KiCad's Arduino_Uno template. Nets: ELEGOO schematic
SmartCar-V3.01 (2018-01-31). Copper routing is NOT published by ELEGOO; tracks, if any,
come from a separate routing step and are not ELEGOO's.
Run on the Mac Mini: python3 make_shield_pcb.py <out_dir>"""
import sys, os, uuid, copy, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse, dump, find, Sym as S
KI = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/'
OUT = sys.argv[1]; NAME = os.path.basename(OUT.rstrip('/'))
U = lambda: str(uuid.uuid4())

# image px (ELEGOO PCB Layout page rendered at 6000 px tall) -> board mm (Uno template frame)
def X(px): return round(0.025011 * px + 79.03, 3)
def Y(py): return round(0.025007 * py + 24.628, 3)

footprints = []
def fp(lib, name, ref, value, x, y, rot, nets, silk_ref=True):
    mod = parse(open(f'{KI}footprints/{lib}.pretty/{name}.kicad_mod').read())
    out = [S('footprint'), f'{lib}:{name}', [S('layer'), 'F.Cu'], [S('uuid'), U()], [S('at'), x, y, rot]]
    for e in mod[2:]:
        if not isinstance(e, list): continue
        h = e[0]
        if h in ('version', 'generator', 'generator_version', 'layer', 'tedit'): continue
        e = copy.deepcopy(e)
        if h == 'property':
            if e[1] == 'Reference': e[2] = ref
            if e[1] == 'Value': e[2] = value
            for a in find(e, 'at'):
                while len(a) < 4: a.append(0)
                a[3] = rot
            if e[1] == 'Reference' and not silk_ref:
                e.append([S('hide'), S('yes')])
        if h == 'pad':
            a = find(e, 'at')[0]
            while len(a) < 4: a.append(0)
            a[3] = (float(a[3]) + rot) % 360 if len(a) > 3 else rot
            n = nets.get(str(e[1]))
            if n: e.insert(len(e), [S('net'), n])
            for k, x_ in enumerate(e):
                if isinstance(x_, list) and x_ and x_[0] == 'uuid': e[k] = [S('uuid'), U()]
        if h in ('fp_line', 'fp_rect', 'fp_circle', 'fp_arc', 'fp_poly', 'fp_text', 'pad'):
            for k, x_ in enumerate(e):
                if isinstance(x_, list) and x_ and x_[0] == 'uuid': e[k] = [S('uuid'), U()]
        out.append(e)
    footprints.append(out)

def row(px_list, py, nets_in_pin_order, ref, value, pins_go, show_ref=False):
    """Connector whose pin 1 is at px_list[0]; pins_go: '+x', '-x', '+y'."""
    rot = {'+y': 0, '+x': 90, '-x': 270, '-y': 180}[pins_go]
    n = len(nets_in_pin_order)
    fp('Connector_PinHeader_2.54mm', f'PinHeader_1x{n:02d}_P2.54mm_Vertical', ref, value,
       X(px_list[0]), Y(py), rot, {str(i + 1): net for i, net in enumerate(nets_in_pin_order)}, silk_ref=show_ref)

# ---- Arduino headers (exact Uno positions from KiCad's template) ----
def hdr(n, x, y, nets, ref, value):
    fp('Connector_PinHeader_2.54mm', f'PinHeader_1x{n:02d}_P2.54mm_Vertical', ref, value, x, y, 90,
       {str(i + 1): net for i, net in enumerate(nets)}, silk_ref=False)
hdr(8, 123.876, 49.2, ['AREF', 'GND', 'D13', 'D12', 'D11', 'D10', 'D9', 'D8'], 'P25', 'UNO D8-D13/GND/AREF')
hdr(8, 145.72, 49.2, ['D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'D1', 'D0'], 'P26', 'UNO D0-D7')
hdr(6, 133.02, 97.46, ['RESET', '+3V3', '+5V', 'GND', 'GND', 'VIN'], 'P27', 'UNO power')
hdr(6, 150.8, 97.46, ['A0', 'A1', 'A2', 'A3', 'A4', 'A5'], 'P28', 'UNO analog')

# ---- 3-pin breakout rows (+5V, GND, signal), 16 digital rows + 4 analog rows ----
drows = [1098.5, 1198.5, 1300.4, 1401.5, 1502.2, 1604.1, 1706.7, 1808.5, 1910.0, 2010.5, 2112.0, 2214.4, 2316.8, 2418.0, 2519.1, 2619.6]
dsig = ['D13', 'D12', 'D11', 'D10', 'D9', 'D8', 'D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'D1', 'D0', 'A4', 'A5']
for i, (py, sig) in enumerate(zip(drows, dsig)):
    row([1477.5], py, ['+5V', 'GND', sig], f'H{i + 1}', f'Breakout {sig}', '+x')
for i, (py, sig) in enumerate(zip([2052.9, 2153.4, 2254.5, 2355.6], ['A3', 'A2', 'A1', 'A0'])):
    row([1095.6], py, ['+5V', 'GND', sig], f'H{17 + i}', f'Breakout {sig}', '+x')
row([1095.8], 1824.1, ['+3V3', 'AREF', 'GND'], 'P21', 'Vref', '+x')
row([1097.0], 2580.2, ['+3V3', '+3V3', '+3V3'], 'P22', '+3.3V', '+x')

# ---- module connectors (pin numbering = ELEGOO schematic) ----
row([2584.6], 1405.5, ['D2', 'D4', 'D10', '+5V', 'GND'], 'P7', '1 Line Tracking', '-x')
row([3243.8], 1406.5, ['D3', '+5V', 'GND'], 'P12', '2 Servo', '-x')
row([2355.0], 1863.8, ['VIN', 'GND'], 'P2', '3 L298N_POWER', '-x')
row([3243.7], 1862.0, ['D5', 'D7', 'D8', 'D9', 'D11', 'D6'], 'P1', '4 L298N_CONTROL', '-x')
row([2218.5], 2294.7, ['+5V', 'A5', 'A4', 'GND'], 'P17', '5 Ultrasonic', '+y')
row([2706.0], 2584.0, ['D12', 'GND', '+5V'], 'P19', '6 IR receiver (1838)', '+x')
row([3443.5], 2371.0, ['D1', 'D0', 'GND', '+5V'], 'P18', '7 Bluetooth UART', '-x')
row([1268.0], 2913.0, ['VBAT_IN', 'GND'], 'P3', 'POWER_IN (GND, Vin)', '-x')

# ---- small parts (centres from pad pairs) ----
def mid(a, b): return round((a + b) / 2, 1)
fp('LED_SMD', 'LED_0805_2012Metric', 'LED2', 'L', X(mid(1428.9, 1512.3)), Y(941.6), 0, {'1': 'GND', '2': 'N_LLED'}, silk_ref=False)
fp('Resistor_SMD', 'R_0805_2012Metric', 'R2', '1K', X(mid(1588.8, 1661.0)), Y(938.0), 0, {'1': 'N_LLED', '2': 'D13'}, silk_ref=False)
fp('LED_SMD', 'LED_0805_2012Metric', 'LED3', 'INF', X(mid(2677.5, 2761.9)), Y(2373.0), 0, {'1': 'D12', '2': 'N_INF'})
fp('Resistor_SMD', 'R_0805_2012Metric', 'R3', '1K', X(mid(2848.8, 2921.5)), Y(2370.0), 0, {'1': 'N_INF', '2': '+5V'})
fp('LED_SMD', 'LED_0805_2012Metric', 'LED1', 'ON', X(1958.5), Y(mid(2835.5, 2918.6)), 90, {'1': 'GND', '2': 'N_ON'})
fp('Resistor_SMD', 'R_0805_2012Metric', 'R1', '1K', X(2039.6), Y(mid(2848.7, 2919.7)), 90, {'1': '+5V', '2': 'N_ON'})
fp('Diode_SMD', 'D_SMA', 'D1', 'M7', X(mid(1454.7, 1456.6)), Y(mid(2774.5, 2951.8)), 90, {'1': 'VIN', '2': 'VBAT_IN'})
# RESET: 2-pin tact switch, pads 7.0 mm apart (approximate footprint, not a library part)
rx, ry = X(mid(1565.4, 1846.6)), Y(2909.5)
footprints.append([S('footprint'), 'ELEGOO_Shield:RESET_2pin_7mm', [S('layer'), 'F.Cu'], [S('uuid'), U()], [S('at'), rx, ry, 0],
    [S('property'), 'Reference', 'SW1', [S('at'), 0, -2.2, 0], [S('layer'), 'F.SilkS'], [S('effects'), [S('font'), [S('size'), 1, 1], [S('thickness'), 0.15]]]],
    [S('property'), 'Value', 'RESET', [S('at'), 0, 2.2, 0], [S('layer'), 'F.Fab'], [S('effects'), [S('font'), [S('size'), 1, 1], [S('thickness'), 0.15]]]],
    [S('fp_rect'), [S('start'), -2.6, -1.4], [S('end'), 2.6, 1.4], [S('stroke'), [S('width'), 0.12], [S('type'), S('solid')]], [S('fill'), S('no')], [S('layer'), 'F.SilkS'], [S('uuid'), U()]],
    [S('pad'), '1', S('thru_hole'), S('oval'), [S('at'), -3.515, 0, 0], [S('size'), 1.7, 1.2], [S('drill'), 0.8], [S('layers'), '*.Cu', '*.Mask'], [S('net'), 'RESET'], [S('uuid'), U()]],
    [S('pad'), '2', S('thru_hole'), S('oval'), [S('at'), 3.515, 0, 0], [S('size'), 1.7, 1.2], [S('drill'), 0.8], [S('layers'), '*.Cu', '*.Mask'], [S('net'), 'GND'], [S('uuid'), U()]]])

# mounting holes (Uno positions, match the two holes in ELEGOO's image)
for i, (hx, hy) in enumerate([(166.04, 64.44), (166.04, 92.38)]):
    fp('MountingHole', 'MountingHole_3.2mm_M3', f'MH{i + 1}', 'M3', hx, hy, 0, {}, silk_ref=False)

# ---- outline: Uno right-hand profile, left edge where ELEGOO's board ends (x = 105.0) ----
pts = [(105.0, 46.66), (163.5, 46.66), (166.04, 49.2), (166.04, 59.36), (168.58, 61.9), (168.58, 96.19),
       (166.04, 98.73), (166.04, 100.0), (105.0, 100.0), (105.0, 46.66)]
edges = [[S('gr_line'), [S('start'), *a], [S('end'), *b], [S('stroke'), [S('width'), 0.1], [S('type'), S('solid')]],
          [S('layer'), 'Edge.Cuts'], [S('uuid'), U()]] for a, b in zip(pts, pts[1:])]

def silk(t, x, y, size=1.0, rot=0):
    return [S('gr_text'), t, [S('at'), x, y, rot], [S('layer'), 'F.SilkS'], [S('uuid'), U()],
            [S('effects'), [S('font'), [S('size'), size, size], [S('thickness'), 0.15]], [S('justify'), S('left')]]]
texts = [silk('L', X(1390), Y(1010), 0.8), silk('R2', X(1700), Y(1010), 0.8), silk('1 Line Tracking', X(2150), Y(1300)), silk('2 SERVO', X(3010), Y(1300)), silk('3 L298N_POWER', X(2150), Y(1760)),
         silk('4 L298N_CONTROL', X(2700), Y(1760)), silk('5 Ultrasonic', X(2120), Y(2200)), silk('6 Infrared', X(2650), Y(2230)),
         silk('7 Bluetooth', X(3110), Y(2230)), 
         [S('gr_text'), 'Rebuilt from ELEGOO published schematic + layout image. Routing is not ELEGOO\'s.', [S('at'), 105.0, 103.0, 0],
          [S('layer'), 'Cmts.User'], [S('uuid'), U()], [S('effects'), [S('font'), [S('size'), 1, 1], [S('thickness'), 0.15]], [S('justify'), S('left')]]]]

# ---- assemble on KiCad's Arduino_Uno template header (layers, setup) ----
tpl = parse(open(f'{KI}template/Arduino_Uno/Arduino_Uno.kicad_pcb').read())
board = [e for e in tpl if not (isinstance(e, list) and e and e[0] in ('footprint', 'gr_line', 'gr_arc', 'gr_rect', 'gr_text', 'gr_circle', 'gr_poly', 'segment', 'via', 'zone', 'net'))]
board = board + footprints + edges + texts
os.makedirs(OUT, exist_ok=True)
open(f'{OUT}/{NAME}.kicad_pcb', 'w').write(dump(board) + '\n')
open(f'{OUT}/{NAME}.kicad_pro', 'w').write('{"meta": {"filename": "%s.kicad_pro", "version": 3}}\n' % NAME)
print('footprints', len(footprints))
