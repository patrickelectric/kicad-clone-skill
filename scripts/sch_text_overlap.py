#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Find text that overlaps other text on the plotted sheets of a schematic (read only).

The sheets are plotted to SVG with kicad-cli; each text is plotted as a group of strokes with its string in a
<desc>, so the boxes measured here are the ones on the page: symbol fields, pin names and numbers, labels,
free text and the drawing sheet.  Two boxes that overlap by more than --tol in both directions are reported.
Text crossing a wire or a symbol body is not checked: look at the PNG (sch_render.sh) and in eeschema.

Exit status 1 when any overlap is found."""
import argparse
import glob
import itertools
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import run_cli  # noqa: E402

GROUP = re.compile(r'<g class="stroked-text"><desc>(.*?)</desc>(.*?)</g>', re.S)
NUM = re.compile(r'(-?\d+(?:\.\d+)?)[ ,](-?\d+(?:\.\d+)?)')


def boxes(svg):
    out = []
    for m in GROUP.finditer(open(svg).read()):
        pts = [(float(x), float(y)) for d in re.findall(r' d="([^"]*)"', m.group(2)) for x, y in NUM.findall(d)]
        if pts:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            text = re.sub(r'&(\w+);', lambda e: {'lt': '<', 'gt': '>', 'amp': '&', 'quot': '"', 'apos': "'"}.get(e.group(1), e.group(0)), m.group(1))
            out.append((min(xs), min(ys), max(xs), max(ys), text))
    return out


def overlaps(bx, tol):
    bx = sorted(bx)
    for i, a in enumerate(bx):
        for b in bx[i + 1:]:
            if b[0] > a[2] - tol:
                break
            if a[4] == b[4] and max(abs(a[i] - b[i]) for i in range(4)) < 0.01:
                continue                         # KiCad plots some texts twice on the same spot
            if min(a[3], b[3]) - max(a[1], b[1]) > tol and min(a[2], b[2]) - max(a[0], b[0]) > tol:
                yield a, b


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('root', help='root .kicad_sch (all sheets are checked)')
    ap.add_argument('--tol', type=float, default=0.1, help='overlap below this, mm, is ignored (default 0.1)')
    a = ap.parse_args()
    out = tempfile.mkdtemp(prefix='sch-svg-')
    run_cli(['sch', 'export', 'svg', '--no-background-color', '-o', out, os.path.basename(a.root)], os.path.dirname(os.path.abspath(a.root)))
    total = 0
    for svg in sorted(glob.glob(os.path.join(out, '*.svg'))):
        bx = boxes(svg)
        found = list(overlaps(bx, a.tol))
        total += len(found)
        print('%s: %d texts, %d overlaps' % (os.path.basename(svg), len(bx), len(found)))
        for p, q in found:
            print('  "%s" at %.2f, %.2f overlaps "%s" at %.2f, %.2f' % (p[4], p[0], p[1], q[4], q[0], q[1]))
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
