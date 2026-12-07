#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Pack the block frames of a schematic sheet into rows, one gap between all neighbours and to the border.

A block is a dashed rectangle with a bold title (see sch_blocks.py); every other item must sit in exactly one
block.  Each block moves by one translation, so connectivity cannot change: its contents by a multiple of
1.27 mm (pins stay on grid), rounded so they never move up or left relative to their frame.  The frames
themselves are stretched to fill their row and column, so all gaps come out equal, and contents are centred in
the room a frame gained.  The paper becomes a User size that fits, with the title block corner kept free.

The layout is a JSON file:
    {"gap": 5.08, "border": 12, "title_block": [110, 36],
     "rows": [["Block A", [["Block B", "Block C"], ["Block D"]]], ["Block E", "Block F"]]}
rows is a column: a list of rows, a row a list of elements, an element a block title or another column.
--print-layout writes the layout the sheet has now (cut along empty lines), as a start to edit.
gap, border and title_block default to [house.schematic] in profile.toml; --gap, --border and --title-block
override the file.  The title block size depends on the drawing sheet: KiCad's default one fits in 110 x 36 mm;
measure a custom .kicad_wks and pass its size.

After a move, ERC exclusion keys that hold a position must follow: run erc_exclusions.py."""
import argparse
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import fmt, load_profile, replace_spans, shift  # noqa: E402
from sch_blocks import blocks, paper  # noqa: E402

EPS = 0.01


def infer(frames, rows=True):
    """guillotine cuts: a column of rows (rows=True) or a row of elements"""
    i0, i1 = (1, 3) if rows else (0, 2)
    fs = sorted(frames, key=lambda f: f['r'][i0])
    groups, end = [], None
    for f in fs:
        if groups and f['r'][i0] < end - EPS:
            groups[-1].append(f)
            end = max(end, f['r'][i1])
        else:
            groups.append([f])
            end = f['r'][i1]
    if len(groups) == 1 and len(fs) > 1:
        other = infer(fs, not rows)
        if len(other) > 1:
            return [other] if rows else [other]
        return [[f['title'] for f in sorted(fs, key=lambda f: (f['r'][1], f['r'][0]))]] if rows else [f['title'] for f in fs]
    if rows:
        return [infer(g, False) for g in groups]
    return [g[0]['title'] if len(g) == 1 else infer(g, True) for g in groups]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('sheet', help='.kicad_sch file')
    ap.add_argument('--layout', help='layout JSON file')
    ap.add_argument('--print-layout', action='store_true', help='print the layout the sheet has now and exit')
    ap.add_argument('-o', '--output', help='write here instead of over the sheet')
    ap.add_argument('--dry-run', action='store_true', help='report what would move, write nothing; exit 1 if anything would')
    ap.add_argument('--gap', type=float, help='gap between frames and to the border, mm')
    ap.add_argument('--border', type=float, help='drawing border inset from the paper edge, mm')
    ap.add_argument('--title-block', type=float, nargs=2, metavar=('W', 'H'), help='room kept for the title block, mm')
    a = ap.parse_args()
    H = load_profile()['house']['schematic']
    s = open(a.sheet).read()
    frames, items, owner, bad = blocks(s)
    if bad:
        raise SystemExit('%d items are not in exactly one block (run sch_blocks.py); move or frame them first' % len(bad))
    F = {f['title']: f for f in frames}
    if len(F) != len(frames):
        raise SystemExit('two blocks share a title')
    if a.print_layout:
        print(json.dumps({'gap': a.gap or H['block_gap'], 'border': a.border or H['border'],
                          'title_block': a.title_block or H['title_block'], 'rows': infer(frames)}, indent=1))
        return
    if not a.layout:
        ap.error('--layout is required (start from --print-layout)')
    L = json.load(open(a.layout))
    G = a.gap or L.get('gap', H['block_gap'])
    B = a.border or L.get('border', H['border'])
    TW, TH = a.title_block or L.get('title_block', H['title_block'])

    def titles(x):
        return [x] if isinstance(x, str) else sum((titles(e) for e in x), [])
    used = titles(L['rows'])
    if sorted(used) != sorted(F):
        raise SystemExit('layout must name every block once: missing %s, unknown or twice %s'
                         % (sorted(set(F) - set(used)), sorted(n for n in set(used) if n not in F or used.count(n) > 1)))
    W = lambda n: F[n]['r'][2] - F[n]['r'][0]
    H = lambda n: F[n]['r'][3] - F[n]['r'][1]

    def nat(e, row=False):
        """natural (w, h): of a block, a row of elements (row=True) or a column of rows"""
        if isinstance(e, str):
            return W(e), H(e)
        if row:
            ws = [nat(x) for x in e]
            return sum(w for w, _ in ws) + G * (len(e) - 1), max(h for _, h in ws)
        rs = [nat(r, True) for r in e]
        return max(w for w, _ in rs), sum(h for _, h in rs) + G * (len(e) - 1)

    place = {}

    def lay_row(row, x, y, w, h):
        extra = (w - nat(row, True)[0]) / len(row)
        for e in row:
            ew = nat(e)[0] + extra
            if isinstance(e, str):
                place[e] = (x, y, x + ew, y + h)
            else:
                lay_col(e, x, y, ew, h)
            x += ew + G

    def lay_col(col, x, y, w, h, last_w=None):
        hs = [nat(r, True)[1] for r in col]
        grow = (h - (sum(hs) + G * (len(col) - 1))) / len(col)
        for i, (r, rh) in enumerate(zip(col, hs)):
            lay_row(r, x, y, last_w if (last_w is not None and i == len(col) - 1) else w, rh + grow)
            y += rh + grow + G

    rows = L['rows']
    CW = max([nat(r, True)[0] for r in rows[:-1]] or [0])
    last_w = CW - TW - G                       # the last row stops short of the title block
    if nat(rows[-1], True)[0] > last_w + EPS:
        CW = nat(rows[-1], True)[0] + TW + G
        last_w = CW - TW - G
    hs = [nat(r, True)[1] for r in rows]
    hs[-1] = max(hs[-1], TH - G)              # and is tall enough for the title block to sit beside it
    CH = sum(hs) + G * (len(rows) - 1)
    y = B + G
    for i, (r, rh) in enumerate(zip(rows, hs)):
        lay_row(r, B + G, y, last_w if i == len(rows) - 1 else CW, rh)
        y += rh + G
    PW, PH = round(CW + 2 * (B + G), 2), round(CH + 2 * (B + G), 2)

    g = lambda v: round(math.ceil((v - EPS) / 1.27) * 1.27, 4)    # contents never closer to the title or the top/left edge
    edits, moved = [], []
    for n, f in F.items():
        o, p = f['r'], place[n]
        fx, fy = p[0] - o[0], p[1] - o[1]
        cx = g(fx + ((p[2] - p[0]) - (o[2] - o[0])) / 2)
        cy = g(fy + ((p[3] - p[1]) - (o[3] - o[1])) / 2)
        f['shift'] = (fx, fy, cx, cy)
        if max(abs(p[i] - o[i]) for i in range(4)) > 1e-3:
            t = s[f['a']:f['b']]
            t = re.sub(r'\(start [-\d.]+ [-\d.]+\)', '(start %s %s)' % (fmt(p[0]), fmt(p[1])), t, count=1)
            t = re.sub(r'\(end [-\d.]+ [-\d.]+\)', '(end %s %s)' % (fmt(p[2]), fmt(p[3])), t, count=1)
            edits.append((f['a'], f['b'], t))
            moved.append('%-36s frame %+8.2f %+8.2f  size %+7.2f %+7.2f  contents %+8.2f %+8.2f'
                         % (n, fx, fy, (p[2] - p[0]) - (o[2] - o[0]), (p[3] - p[1]) - (o[3] - o[1]), cx, cy))
    for a_, b_, k in items:
        if a_ not in owner:
            continue
        fx, fy, cx, cy = frames[owner[a_]]['shift']
        dx, dy = (fx, fy) if a_ == frames[owner[a_]]['ta'] else (cx, cy)
        if abs(dx) > 1e-3 or abs(dy) > 1e-3:
            edits.append((a_, b_, shift(s[a_:b_], dx, dy)))
    name, pw, ph = paper(s)
    new_paper = abs(pw - PW) > EPS or abs(ph - PH) > EPS or name != 'User'
    print('paper %s %.2f x %.2f -> User %.2f x %.2f, %d frames, %d items to move' % (name, pw, ph, PW, PH, len(frames), len(edits) - len(moved)))
    for m in moved:
        print(m)
    if not edits and not new_paper:
        print('no change')
        return
    if a.dry_run:
        sys.exit(1)
    s = replace_spans(s, edits)
    if new_paper:
        s, k = re.subn(r'\(paper "[^"]*"(?: [\d.]+ [\d.]+)?(?: portrait)?\)', '(paper "User" %s %s)' % (fmt(PW), fmt(PH)), s)
        assert k == 1
    open(a.output or a.sheet, 'w').write(s)
    print('written', a.output or a.sheet)


if __name__ == '__main__':
    main()
