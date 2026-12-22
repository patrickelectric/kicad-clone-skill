#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check the block frames of a schematic sheet (read only).

A block is a dashed rectangle with a bold title text in its top-left corner (solid rectangles are drawings).  Every other top-level item must lie in
exactly one frame: a wire by all its points, a symbol, label or text by its anchor.  The report lists items that
belong to no frame or to several (a wire running between blocks), points of an item outside its frame (fields
too, hidden ones as warnings), the gaps between neighbouring frames, the margins to the drawing border, and
frames (or items of a sheet without frames) in the title block corner.

The title block corner is house.schematic.title_block wide and high, inside the drawing border
(house.schematic.border) at the bottom right of the paper.

Exit status 1 when an item has no single frame, a visible point is outside its frame, frames come closer than
--min-gap, a frame or item is in the title block corner, or --gap is given and a neighbour gap or margin differs
from it."""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import COORD, HEAD, load_profile, points, top_items  # noqa: E402

FIELD = re.compile(r'\(property "(?:[^"\\]|\\.)*" "(?:[^"\\]|\\.)*"\s+\(at ([-\d.]+) ([-\d.]+)[^)]*\)(.*?)\n\t\t\)', re.S)


def inside(r, p, eps=1e-6):
    return r[0] - eps <= p[0] <= r[2] + eps and r[1] - eps <= p[1] <= r[3] + eps


def blocks(s):
    """frames [{'r': (x0, y0, x1, y1), 'title', 'a', 'b', 'ta'}], items [(a, b, kind)], owner {item start: frame index}, bad items"""
    items = [(a, b, k) for a, b, k in top_items(s) if k not in HEAD]
    texts = []
    for a, b, k in items:
        if k == 'text' and '(bold yes)' in s[a:b]:
            x, y = points(s[a:b])[0]
            texts.append((x, y, re.match(r'\(text "((?:[^"\\]|\\.)*)"', s[a:b]).group(1), a))
    frames = []
    for a, b, k in items:
        if k != 'rectangle' or '(type dash)' not in s[a:b]:
            continue
        (x0, y0), (x1, y1) = points(s[a:b])[:2]
        r = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        tt = sorted((abs(x - r[0]) + abs(y - r[1]), n, ta) for x, y, n, ta in texts if inside(r, (x, y)))
        if tt:                                   # a rectangle without a title is a drawing, not a block
            frames.append(dict(r=r, title=tt[0][1], ta=tt[0][2], a=a, b=b))
    owner, bad = {}, []
    for a, b, k in items:
        if any(f['a'] == a for f in frames):
            continue
        p = points(s[a:b])
        p = p if k in ('wire', 'bus', 'polyline') else p[:1]
        hit = [i for i, f in enumerate(frames) if all(inside(f['r'], q) for q in p)]
        if len(hit) == 1:
            owner[a] = hit[0]
        else:
            bad.append((k, p[:2], [frames[i]['title'] for i in hit]))
    return frames, items, owner, bad


def gaps(frames):
    """gap from each frame to its nearest neighbour on the right and below (overlapping in the other axis)"""
    out = []
    for i, f in enumerate(frames):
        r = f['r']
        right = [g['r'][0] - r[2] for g in frames if g is not f and g['r'][0] >= r[2] - 1e-6 and g['r'][1] < r[3] and g['r'][3] > r[1]]
        below = [g['r'][1] - r[3] for g in frames if g is not f and g['r'][1] >= r[3] - 1e-6 and g['r'][0] < r[2] and g['r'][2] > r[0]]
        if right:
            out.append((f['title'], 'right', min(right)))
        if below:
            out.append((f['title'], 'below', min(below)))
    return out


def paper(s):
    m = re.search(r'\(paper "([^"]+)"(?: ([\d.]+) ([\d.]+))?( portrait)?\)', s)
    sizes = {'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594), 'A0': (1189, 841),
             'A': (279.4, 215.9), 'B': (431.8, 279.4), 'C': (558.8, 431.8), 'D': (863.6, 558.8), 'E': (1117.6, 863.6)}
    if m.group(1) == 'User':
        w, h = float(m.group(2)), float(m.group(3))
    else:
        w, h = sizes[m.group(1)]
    if m.group(4):
        w, h = h, w
    return m.group(1), w, h


def bbox(t):
    p = [(float(m.group(2)), float(m.group(3))) for m in COORD.finditer(t)]
    return (min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p), max(y for _, y in p)) if p else None


def overlaps(r, t):
    """the rectangle r and t share, None when they only touch or miss"""
    o = (max(r[0], t[0]), max(r[1], t[1]), min(r[2], t[2]), min(r[3], t[3]))
    if r[2] - r[0] < 1e-6 or r[3] - r[1] < 1e-6:    # a point or a straight line has no area: inside counts
        return o if o[0] <= o[2] + 1e-6 and o[1] <= o[3] + 1e-6 else None
    return o if o[0] < o[2] - 1e-6 and o[1] < o[3] - 1e-6 else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('sheet', help='.kicad_sch file')
    ap.add_argument('--border', type=float, help='drawing border inset from the paper edge, mm (default house.schematic.border)')
    ap.add_argument('--title-block', type=float, nargs=2, metavar=('W', 'H'), help='title block corner, mm (default house.schematic.title_block)')
    ap.add_argument('--gap', type=float, help='expected gap between neighbours and to the border, mm (e.g. 5.08)')
    ap.add_argument('--min-gap', type=float, default=2.54, help='smallest allowed gap between two frames, mm')
    ap.add_argument('-q', '--quiet', action='store_true', help='only the summary')
    a = ap.parse_args()
    H = load_profile()['house']['schematic']
    border = H['border'] if a.border is None else a.border
    TW, TH = a.title_block or H['title_block']
    s = open(a.sheet).read()
    frames, items, owner, bad = blocks(s)
    name, pw, ph = paper(s)
    T = (pw - border - TW, ph - border - TH, pw - border, ph - border)
    fail = False
    # a sheet without frames (an overview page) is checked item by item
    checked = [(f['title'], f['r']) for f in frames] if frames else [(k, bbox(s[a_:b_])) for a_, b_, k in items]
    for n, r in checked:
        o = overlaps(r, T) if r else None
        if o:
            print('TITLE BLOCK: %s %s overlaps the title block corner (%.2f %.2f)-(%.2f %.2f) at (%.2f %.2f)-(%.2f %.2f)'
                  % ('frame' if frames else 'item', '"%s"' % n if frames else n, *T, *o)); fail = True
    if not frames:
        print('no block frames (dashed rectangles with a bold title)')
        sys.exit(1 if fail else 0)
    if not a.quiet:
        for f in frames:
            r = f['r']
            print('%-40s %8.2f %8.2f  %7.2f x %6.2f' % (f['title'], r[0], r[1], r[2] - r[0], r[3] - r[1]))
    for k, p, hit in bad:
        print('NOT IN ONE FRAME: %s at %s, frames %s' % (k, p, hit)); fail = True
    hidden = 0
    for a_, b_, k in items:
        if a_ not in owner:
            continue
        t, r = s[a_:b_], frames[owner[a_]]['r']
        hid = {m.start(1) for m in FIELD.finditer(t) if '(hide yes)' in m.group(3)}
        for m in COORD.finditer(t):
            p = (float(m.group(2)), float(m.group(3)))
            if not inside(r, p):
                if m.start(2) in hid:
                    hidden += 1
                    print('warning: hidden field of %s outside "%s" at %s' % (k, frames[owner[a_]]['title'], p))
                else:
                    print('OUTSIDE: %s point %s outside "%s"' % (k, p, frames[owner[a_]]['title'])); fail = True
    g = gaps(frames)
    vals = sorted({round(v, 3) for _, _, v in g})
    R = [f['r'] for f in frames]
    marg = (min(r[0] for r in R) - border, min(r[1] for r in R) - border, pw - border - max(r[2] for r in R), ph - border - max(r[3] for r in R))
    print('paper %s %.2f x %.2f mm, %d frames, %d items, %d not in one frame, %d hidden fields outside' % (name, pw, ph, len(frames), len(items), len(bad), hidden))
    print('neighbour gaps %s, margins L %.2f T %.2f R %.2f B %.2f' % (vals, *marg))
    if g and min(vals) < a.min_gap - 1e-3:
        print('FRAMES TOO CLOSE: %.2f < %.2f' % (min(vals), a.min_gap)); fail = True
    if a.gap is not None:
        off = [x for x in vals + [round(m, 3) for m in marg] if abs(x - a.gap) > 0.01]
        if off:
            print('NOT EVEN: gaps or margins %s differ from %.2f' % (off, a.gap)); fail = True
    sys.exit(1 if fail else 0)


if __name__ == '__main__':
    main()
