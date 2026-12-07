#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""What changed between two boards: footprints moved, rotated or flipped, their fields and graphics (reference
and value position, silk, fab and user drawings, text), tracks and vias added or removed, zone outlines, and
board-level graphics and text.  Use it to read a hand edit before explaining it.  Read only.

Footprint graphics are compared in the footprint's own frame, so a moved part shows only as moved.  Pads, 3D
models and the zone fill are left out.

Each board is a .kicad_pcb path or REV:path (a git revision, e.g. HEAD:board/board.kicad_pcb).

  pcb_diff.py HEAD:board/board.kicad_pcb board/board.kicad_pcb
  pcb_diff.py --net GND old.kicad_pcb new.kicad_pcb

Exits 1 when the boards differ."""
import argparse
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import Board, first, kids, props  # noqa: E402

SKIP = {'uuid', 'tstamp'}
FP_GRAPHICS = ('property', 'fp_text', 'fp_line', 'fp_rect', 'fp_circle', 'fp_arc', 'fp_poly', 'fp_text_box')
GRAPHICS = ('gr_line', 'gr_rect', 'gr_circle', 'gr_arc', 'gr_poly', 'gr_curve', 'gr_text', 'gr_text_box', 'dimension')


def load(spec):
    if ':' in spec and not os.path.exists(spec):
        rev, path = spec.split(':', 1)
        top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
        rel = os.path.relpath(os.path.abspath(path), top)
        text = subprocess.run(['git', '-C', top, 'show', '%s:%s' % (rev, rel)], capture_output=True, text=True, check=True).stdout
        f = tempfile.NamedTemporaryFile('w', suffix='.kicad_pcb', delete=False)
        f.write(text)
        f.close()
        spec = f.name
    return Board(spec)


def canon(node):
    """a node as text, without uuids, so the same item compares equal across saves"""
    if not isinstance(node, list):
        return node
    return '(' + ' '.join(str(canon(c)) for c in node if not (isinstance(c, list) and c and c[0] in SKIP)) + ')'


def graphics(b):
    """footprint fields and graphics per reference, and board-level graphics, as sets of canonical text"""
    out = set()
    for f in kids(b.tree, 'footprint'):
        ref = props(f).get('Reference', '')
        for c in f[1:]:
            if isinstance(c, list) and c and c[0] in FP_GRAPHICS:
                out.add(('fp', ref, canon(c)))
    for c in b.tree[1:]:
        if isinstance(c, list) and c and c[0] in GRAPHICS:
            layer = first(c, 'layer')
            out.add(('board', layer[1] if layer else '', canon(c)))
    return out


def items(b, nets):
    r = lambda v: round(v, 3)  # noqa: E731
    keep = lambda n: not nets or n in nets  # noqa: E731
    fps = {f['ref']: (r(f['at'][0]), r(f['at'][1]), f['angle'], f['side'], f['lib']) for f in b.fps}
    tr = set()
    for t in b.tracks:
        if keep(t['net']):
            a, c = sorted([(r(t['a'][0]), r(t['a'][1])), (r(t['b'][0]), r(t['b'][1]))])
            tr.add(('track', t['net'], t['layer'], a, c, r(t['w'])))
    for v in b.vias:
        if keep(v['net']):
            tr.add(('via', v['net'], (r(v['at'][0]), r(v['at'][1])), r(v['size']), r(v['drill'])))
    zs = {('zone', z['net'], ' '.join(z['layers']), tuple((round(x, 2), round(y, 2)) for x, y in z['pts']))
          for z in b.zones if keep(z['net'])}
    return fps, tr, zs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('old')
    ap.add_argument('new')
    ap.add_argument('--net', action='append', help='only the tracks, vias and zones of these nets (repeatable)')
    a = ap.parse_args()
    old, new = load(a.old), load(a.new)
    fa, ta, za = items(old, a.net)
    fb, tb, zb = items(new, a.net)
    ga, gb = (set() if a.net else graphics(old)), (set() if a.net else graphics(new))
    n = 0
    for ref in sorted(set(fa) | set(fb)):
        if fa.get(ref) != fb.get(ref):
            n += 1
            print('footprint %-10s %s -> %s' % (ref, fa.get(ref), fb.get(ref)))
    for sign, s in (('-', ta - tb), ('+', tb - ta)):
        for t in sorted(s, key=str):
            n += 1
            print(sign, *t)
    for sign, s in (('-', za - zb), ('+', zb - za)):
        for z in sorted(s, key=str):
            n += 1
            print(sign, z[0], z[1], z[2], '%d points' % len(z[3]), z[3][:4], '...' if len(z[3]) > 4 else '')
    for sign, s in (('-', ga - gb), ('+', gb - ga)):
        for g in sorted(s, key=str):
            n += 1
            print(sign, g[0], g[1], g[2][:160] + ('...' if len(g[2]) > 160 else ''))
    print('%d differences' % n)
    sys.exit(1 if n else 0)


if __name__ == '__main__':
    main()
