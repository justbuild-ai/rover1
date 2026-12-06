"""Tiny S-expression reader/writer for KiCad files."""
import re
TOK = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)')
class Sym(str): pass   # bare atom
def parse(text):
    stack, cur = [], []
    for m in TOK.finditer(text):
        t = m.group(1)
        if t == '(':
            stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        elif t.startswith('"'):
            cur.append(bytes(t[1:-1], 'utf-8').decode('unicode_escape') if '\\' in t else t[1:-1])
        else:
            cur.append(Sym(t))
    return cur[0]
def dump(e, ind=0):
    if isinstance(e, list):
        simple = all(not isinstance(x, list) for x in e)
        if simple: return '(' + ' '.join(dump(x) for x in e) + ')'
        out = '(' + ' '.join(dump(x) for x in e if not isinstance(x, list))
        for x in e:
            if isinstance(x, list): out += '\n' + '  ' * (ind + 1) + dump(x, ind + 1)
        return out + '\n' + '  ' * ind + ')'
    if isinstance(e, Sym): return str(e)
    if isinstance(e, (int, float)): return repr(round(e, 4)) if isinstance(e, float) else str(e)
    return '"' + str(e).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
def find(e, head): return [x for x in e if isinstance(x, list) and x and x[0] == head]
