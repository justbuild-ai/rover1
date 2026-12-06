"""ELEGOO UNO R3 (the board on the car): KiCad rebuild, STARTING SKELETON.
Exact today: board outline, the 4 header rows (incl. SDA/SCL), 4 mounting holes. These are the
Uno-standard positions (KiCad's Arduino_Uno template), which ELEGOO's board shares.
NOT yet in it: ELEGOO's parts (SMD ATmega328P, HT42B534 USB chip, regulator, etc.) and traces.
ELEGOO publishes no schematic or layout; those come from bare-board photos + beep tests.
Run on the Mac Mini: python3 make_uno_elegoo_pcb.py <out_dir>"""
import sys, os, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse, dump, Sym as S
KI = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/'
OUT = sys.argv[1]; NAME = os.path.basename(OUT.rstrip('/'))
tpl = parse(open(f'{KI}template/Arduino_Uno/Arduino_Uno.kicad_pcb').read())
names = {'J1': 'Digital D8-D13 GND AREF SDA SCL', 'J2': 'Digital D8-D13 GND AREF SDA SCL', 'J3': 'Power', 'J4': 'Digital D0-D7'}
def note(t, x, y, layer, size):
    return [S('gr_text'), t, [S('at'), x, y, 0], [S('layer'), layer], [S('uuid'), str(uuid.uuid4())],
            [S('effects'), [S('font'), [S('size'), size, size], [S('thickness'), 0.15]], [S('justify'), S('left')]]]
board = list(tpl)
board.append(note('ELEGOO UNO R3 (car board) - skeleton', 105.5, 75.0, 'F.SilkS', 1.2))
board.append(note('Exact: outline, headers, holes (Uno standard). Parts + traces pending bare-board photos.', 100.0, 104.0, 'Cmts.User', 1.0))
os.makedirs(OUT, exist_ok=True)
open(f'{OUT}/{NAME}.kicad_pcb', 'w').write(dump(board) + '\n')
open(f'{OUT}/{NAME}.kicad_pro', 'w').write('{"meta": {"filename": "%s.kicad_pro", "version": 3}}\n' % NAME)
print('ok', NAME)
