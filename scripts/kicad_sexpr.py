# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Shared helpers for the KiCad scripts: top-level item parsing, coordinate shifts, netlists and kicad-cli."""
import math
import os
import re
import shutil
import subprocess
import tempfile

COORD = re.compile(r'\((at|xy|start|end|center|mid) ([-\d.]+) ([-\d.]+)')
HEAD = {'version', 'generator', 'generator_version', 'uuid', 'paper', 'title_block', 'lib_symbols',
        'sheet_instances', 'embedded_fonts'}


def top_items(s):
    """(start, end, kind) of every top-level (item ...) of a KiCad file, found by bracket matching.

    A regex on indentation is not enough: KiCad tools sometimes leave a block (lib_symbols) closed with
    spaces, and a pattern looking for '\\n\\t)' then swallows the next item."""
    out, depth, start, instr, i = [], 0, None, False, 0
    while i < len(s):
        ch = s[i]
        if instr:
            if ch == '\\':
                i += 1
            elif ch == '"':
                instr = False
        elif ch == '"':
            instr = True
        elif ch == '(':
            depth += 1
            if depth == 2:
                start = i
        elif ch == ')':
            if depth == 2:
                out.append((start, i + 1, re.match(r'\((\w+)', s[start:start + 64]).group(1)))
            depth -= 1
        i += 1
    if depth != 0:
        raise ValueError('unbalanced brackets')
    return out


def points(t):
    return [(float(m.group(2)), float(m.group(3))) for m in COORD.finditer(t)]


def shift(t, dx, dy):
    """move every coordinate of an item (fields of a symbol included)"""
    return COORD.sub(lambda m: '(%s %s %s' % (m.group(1), fmt(float(m.group(2)) + dx), fmt(float(m.group(3)) + dy)), t)


def fmt(v):
    v = round(v, 4)
    return str(int(v)) if v == int(v) else repr(v)


def replace_spans(s, edits):
    """apply (start, end, text) edits, which must not overlap"""
    for a, b, t in sorted(edits, reverse=True):
        s = s[:a] + t + s[b:]
    return s


def kicad_cli():
    for c in (os.environ.get('KICAD_CLI'), shutil.which('kicad-cli'),
              '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'):
        if c and os.path.exists(c):
            return c
    raise SystemExit('kicad-cli not found: set KICAD_CLI')


# DRC violation types that are copper problems: a board with any of them is not done.  pcb_drc and pcb_route share it.
COPPER_PROBLEMS = frozenset({
    'clearance', 'shorting_items', 'tracks_crossing', 'hole_clearance', 'via_dangling', 'track_dangling',
    'copper_edge_clearance', 'hole_to_hole', 'annular_width', 'track_width', 'via_diameter', 'drill_out_of_range',
    'starved_thermal', 'connection_width'})


def copper_problems(report):
    """Copper problems in a kicad-cli DRC JSON report, leaving out the ones set to severity ignore"""
    return [v for v in report.get('violations', []) if v['type'] in COPPER_PROBLEMS and v.get('severity') != 'ignore']


def run_cli(args, cwd):
    """kicad-cli from the project directory, so the project libraries and rules are found"""
    r = subprocess.run([kicad_cli()] + args, cwd=cwd, capture_output=True, text=True)
    if r.returncode not in (0, 5):          # 5: ERC/DRC found violations, the report is still written
        raise SystemExit('kicad-cli %s failed:\n%s%s' % (' '.join(args), r.stdout, r.stderr))
    return r.stdout


def git_project(spec):
    """'REV:path/to/file' -> a temporary checkout of that file's directory at REV, and the file in it"""
    rev, path = spec.split(':', 1)
    top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
    rel = os.path.relpath(os.path.abspath(path), top)
    d = os.path.dirname(rel)
    tmp = tempfile.mkdtemp(prefix='kicad-%s-' % rev.replace('/', '_'))
    arch = subprocess.run(['git', '-C', top, 'archive', rev, d or '.'], capture_output=True, check=True).stdout
    subprocess.run(['tar', '-x', '-C', tmp] + (['--strip-components', str(d.count('/') + 1)] if d else []), input=arch, check=True)
    lib = os.path.join(top, d, 'lib')
    if os.path.isdir(lib) and not os.path.exists(os.path.join(tmp, 'lib')):
        os.symlink(lib, os.path.join(tmp, 'lib'))          # project libraries stay out of git in some projects
    return tmp, os.path.join(tmp, os.path.basename(rel))


def netlist(path):
    """components {ref: (value, footprint)} and nets {name: frozenset((ref, pin))} of a .net file,
    or of a .kicad_sch / REV:file.kicad_sch exported with kicad-cli"""
    if ':' in path and not os.path.exists(path):
        _, path = git_project(path)
    if path.endswith('.kicad_sch'):
        out = os.path.join(tempfile.mkdtemp(prefix='netlist-'), 'n.net')
        run_cli(['sch', 'export', 'netlist', '-o', out, os.path.basename(path)], os.path.dirname(os.path.abspath(path)))
        path = out
    s = open(path).read()
    comps = {m.group(1): (m.group(2), m.group(3)) for m in
             re.finditer(r'\(comp\s+\(ref "([^"]+)"\)\s+\(value "([^"]*)"\)\s+\(footprint "([^"]*)"\)', s)}
    nets = {}
    for m in re.finditer(r'\(net\s+\(code "\d+"\)\s+\(name "((?:[^"\\]|\\.)*)"\)(.*?)\n\t\t\)', s, re.S):
        nets[m.group(1)] = frozenset(re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', m.group(2)))
    return comps, nets


# --- whole-file tree, for the board checks ------------------------------------------------------------------

TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')


def parse(text):
    """the s-expression as nested lists, strings unquoted"""
    stack = [[]]
    for t in TOKEN.findall(text):
        if t == '(':
            stack.append([])
        elif t == ')':
            item = stack.pop()
            stack[-1].append(item)
        else:
            stack[-1].append(t[1:-1].replace('\\"', '"') if t[0] == '"' else t)
    return stack[0][0]


def kids(node, name):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == name]


def first(node, name):
    k = kids(node, name)
    return k[0] if k else None


def props(node):
    return {p[1]: p[2] for p in kids(node, 'property') if len(p) > 2}


def rotate(x, y, deg):
    """KiCad rotation: positive is counter-clockwise on screen, with y pointing down"""
    a = math.radians(deg)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


class Board:
    """tracks, vias, pads and footprints of a .kicad_pcb, read directly (KiCad 7 to 10), coordinates in mm.

    track: dict(net, layer, a, b, w)       via: dict(net, at, size, drill, layers)
    pad:   dict(ref, num, net, at, size, angle, shape, rratio, kind, layers, drill, fp)
    fp:    dict(ref, lib, at, angle, side, props, pads, attr)
    zone:  dict(net, layers, keepout, pts)   one per outline polygon, not the fill"""

    def __init__(self, path):
        self.path = path
        self.tree = parse(open(path).read())
        names = {n[1]: n[2] for n in kids(self.tree, 'net') if len(n) > 2}      # KiCad <= 9: (net 3 "name")
        net = lambda node: names.get(first(node, 'net')[1], first(node, 'net')[1]) if first(node, 'net') else ''  # noqa: E731
        xy = lambda node, k: tuple(map(float, first(node, k)[1:3]))  # noqa: E731
        self.tracks, self.vias, self.pads, self.fps = [], [], [], []
        for s in kids(self.tree, 'segment'):
            self.tracks.append(dict(net=net(s), layer=first(s, 'layer')[1], a=xy(s, 'start'), b=xy(s, 'end'),
                                    w=float(first(s, 'width')[1])))
        for v in kids(self.tree, 'via'):
            self.vias.append(dict(net=net(v), at=xy(v, 'at'), size=float(first(v, 'size')[1]),
                                  drill=float(first(v, 'drill')[1]), layers=first(v, 'layers')[1:]))
        for f in kids(self.tree, 'footprint'):
            at = first(f, 'at')
            fx, fy, fa = float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0
            p = props(f)
            fp = dict(ref=p.get('Reference', ''), lib=f[1], at=(fx, fy), angle=fa, side=first(f, 'layer')[1][0],
                      props=p, pads=[], attr=(first(f, 'attr') or [None])[1:])
            for pd in kids(f, 'pad'):
                pa = first(pd, 'at')
                dx, dy = rotate(float(pa[1]), float(pa[2]), fa)
                dr = first(pd, 'drill')
                drill = [float(v) for v in dr[1:] if isinstance(v, str) and v.replace('.', '', 1).isdigit()][:2] if dr else []
                pad = dict(ref=fp['ref'], num=pd[1], kind=pd[2], shape=pd[3], at=(fx + dx, fy + dy),
                           angle=float(pa[3]) if len(pa) > 3 else 0.0, size=tuple(map(float, first(pd, 'size')[1:3])),
                           layers=first(pd, 'layers')[1:], net=net(pd), drill=drill, fp=fp,
                           rratio=float(first(pd, 'roundrect_rratio')[1]) if first(pd, 'roundrect_rratio') else 0.0)
                fp['pads'].append(pad)
                self.pads.append(pad)
            self.fps.append(fp)
        self.zones = []
        for z in kids(self.tree, 'zone'):
            layers = (first(z, 'layers') or first(z, 'layer'))[1:]
            for poly in kids(z, 'polygon'):
                self.zones.append(dict(net=net(z), layers=layers, keepout=first(z, 'keepout') is not None,
                                       pts=[tuple(map(float, p[1:3])) for p in kids(first(poly, 'pts'), 'xy')]))

    def copper_layers(self):
        return [l[1] for l in first(self.tree, 'layers')[1:] if isinstance(l, list) and l[1].endswith('.Cu')]

    def outline(self):
        """bounding box (x0, y0, x1, y1) of the board-level Edge.Cuts shapes"""
        pts = []
        for c in self.tree[1:]:
            if isinstance(c, list) and c and c[0] in ('gr_line', 'gr_rect', 'gr_arc', 'gr_poly', 'gr_circle') \
                    and first(c, 'layer') and first(c, 'layer')[1] == 'Edge.Cuts':
                if c[0] == 'gr_poly':
                    pts += [tuple(map(float, p[1:3])) for p in kids(first(c, 'pts'), 'xy')]
                elif c[0] == 'gr_circle':
                    (cx, cy), (ex, ey) = [tuple(map(float, first(c, k)[1:3])) for k in ('center', 'end')]
                    r = math.hypot(ex - cx, ey - cy)
                    pts += [(cx - r, cy - r), (cx + r, cy + r)]
                elif c[0] == 'gr_arc':
                    pts += arc_extremes(*[tuple(map(float, first(c, k)[1:3])) for k in ('start', 'mid', 'end')])
                else:
                    pts += [tuple(map(float, first(c, k)[1:3])) for k in ('start', 'end')]
        if not pts:
            raise SystemExit('no Edge.Cuts outline on the board')
        return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


def arc_extremes(s, m, e):
    """end points of the arc through s, m, e plus every point where it crosses an axis of its circle (its extremes)"""
    d = 2 * (s[0] * (m[1] - e[1]) + m[0] * (e[1] - s[1]) + e[0] * (s[1] - m[1]))
    if abs(d) < 1e-12:
        return [s, m, e]
    q = [p[0] ** 2 + p[1] ** 2 for p in (s, m, e)]
    cx = (q[0] * (m[1] - e[1]) + q[1] * (e[1] - s[1]) + q[2] * (s[1] - m[1])) / d
    cy = (q[0] * (e[0] - m[0]) + q[1] * (s[0] - e[0]) + q[2] * (m[0] - s[0])) / d
    r = math.hypot(s[0] - cx, s[1] - cy)
    ang = [math.atan2(p[1] - cy, p[0] - cx) for p in (s, m, e)]
    ccw = (ang[1] - ang[0]) % (2 * math.pi) < (ang[2] - ang[0]) % (2 * math.pi)
    sweep = (ang[2] - ang[0]) % (2 * math.pi)
    pts = [s, e]
    for k in range(4):
        a = k * math.pi / 2
        off = (a - ang[0]) % (2 * math.pi) if ccw else (ang[0] - a) % (2 * math.pi)
        if off <= (sweep if ccw else 2 * math.pi - sweep):
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def on_layer(layers, layer):
    """a pad's layer list ('*.Cu', 'F&B.Cu') holds the layer"""
    return layer in layers or '*.Cu' in layers or ('F&B.Cu' in layers and layer in ('F.Cu', 'B.Cu'))


def pad_hit(pad, x, y, grow=0.0):
    """the point lies on the pad grown by grow mm: circle, oval, rect and roundrect exact, custom as its rect"""
    u, v = rotate(x - pad['at'][0], y - pad['at'][1], -pad['angle'])
    w, h = pad['size']
    r = {'circle': w / 2, 'oval': min(w, h) / 2, 'roundrect': pad['rratio'] * min(w, h)}.get(pad['shape'], 0.0)
    qx, qy = max(abs(u) - (w / 2 - r), 0.0), max(abs(v) - (h / 2 - r), 0.0)
    return math.hypot(qx, qy) - r <= grow + 1e-9


def seg_dist(p, a, b):
    """distance from point p to segment ab"""
    (px, py), (ax, ay), (bx, by) = p, a, b
    L = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L))
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay))


def load_profile(path=None):
    """profile.toml at the root of this repository (or $KICAD_PROFILE), as a dict"""
    import tomllib
    path = path or os.environ.get('KICAD_PROFILE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'profile.toml')
    with open(path, 'rb') as f:
        return tomllib.load(f)


def in_poly(p, pts):
    """point in polygon, even-odd rule"""
    x, y, inside = p[0], p[1], False
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
    return inside


def poly_edge_dist(p, pts):
    return min(seg_dist(p, a, b) for a, b in zip(pts, pts[1:] + pts[:1]))
