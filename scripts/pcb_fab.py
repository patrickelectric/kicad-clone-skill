#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""JLC and house checks on a whole .kicad_pcb, read directly (no pcbnew).  Read only.  Values from profile.toml.

errors (exit 1):
  mounting   a mounting hole whose exposed copper ring (pad radius - drill radius) is outside house.pcb.mounting_ring
  attr       an assembled part (LCSC field) with only SMD pads that is not marked SMD: the Fabrication Toolkit
             leaves it out of the position file (easyeda2kicad footprints do this)
  lcsc       a second LCSC field (easyeda2kicad's "LCSC Part") that the BOM export may pick instead of LCSC
  datasheet  a local datasheet path (${KIPRJMOD}/...) that does not exist
notes:
  board      size, layer count, and whether JLC adds rails (under jlc.pcb.panel_min)
  bottom     assembled parts on the bottom: a second setup and stencil
  hand       parts without an LCSC field: JLC leaves them out, they are soldered by hand
  values     one value in two footprints, or in one footprint with two LCSC numbers: two BOM lines where one
             would do
  remote     assembled parts whose datasheet is missing or only a URL"""
import argparse
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import Board, load_profile  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board', help='.kicad_pcb file')
    ap.add_argument('--profile', help='profile.toml to use (default: the one in this repository)')
    a = ap.parse_args()
    prof = load_profile(a.profile)
    b = Board(a.board)
    here = os.path.dirname(os.path.abspath(a.board))
    errors = collections.Counter()

    def err(check, text):
        errors[check] += 1
        print('error  %-9s %s' % (check, text))

    x0, y0, x1, y1 = b.outline()
    w, h = x1 - x0, y1 - y0
    pw, ph = prof['jlc']['pcb']['panel_min']
    print('note   board     %.1f x %.1f mm, %d copper layers%s' % (w, h, len(b.copper_layers()),
          ', under %d x %d: JLC adds rails or a panel (fee on the quote)' % (pw, ph) if w < pw or h < ph else ''))

    lo, hi = prof['house']['pcb']['mounting_ring']
    for f in b.fps:
        if not f['lib'].split(':')[-1].startswith('MountingHole'):
            continue
        holes = [p for p in f['pads'] if p['drill']]
        if not holes:
            continue
        drill = max(p['drill'][0] for p in holes)
        ring = max(min(p['size']) for p in f['pads']) / 2 - drill / 2 if any(p['kind'] != 'np_thru_hole' for p in f['pads']) else 0.0
        if not lo - 1e-6 <= ring <= hi + 1e-6:
            err('mounting', '%s %s: exposed ring %.2f mm, wanted %.1f to %.1f' % (f['ref'], f['lib'], ring, lo, hi))

    parts = [f for f in b.fps if f['props'].get('LCSC')]
    for f in parts:
        if f['pads'] and all(p['kind'] == 'smd' for p in f['pads']) and 'smd' not in f['attr']:
            err('attr', '%s %s: only SMD pads but attribute %s' % (f['ref'], f['lib'], ' '.join(f['attr']) or 'none'))
        extra = [k for k in f['props'] if k != 'LCSC' and re.fullmatch(r'LCSC[ _]?(Part|#|Part ?#|ID)?', k, re.I)]
        if extra:
            err('lcsc', '%s: fields %s next to LCSC %s' % (f['ref'], ', '.join('%s=%s' % (k, f['props'][k]) for k in extra), f['props']['LCSC']))
    remote = []
    for f in b.fps:
        ds = f['props'].get('Datasheet', '').strip()
        if ds.startswith('${KIPRJMOD}'):
            path = os.path.normpath(ds.replace('${KIPRJMOD}', here))
            if not os.path.exists(path):
                err('datasheet', '%s: %s not found' % (f['ref'], ds))
        elif f in parts and not re.match(r'^(C|R|L|FB)\d', f['ref']):
            remote.append(f['ref'])

    bottom = sorted(f['ref'] for f in parts if f['side'] == 'B')
    if bottom:
        print('note   bottom    %d assembled parts on the bottom, a second setup and stencil: %s' % (len(bottom), ' '.join(bottom)))
    hand = sorted(f['ref'] for f in b.fps if f not in parts and f['pads'])
    if hand:
        print('note   hand      no LCSC field, left out by JLC: %s' % ' '.join(hand))
    by_value = collections.defaultdict(set)
    for f in parts:
        by_value[f['props'].get('Value', '')].add(f['lib'].split(':')[-1])
    for v, libs in sorted(by_value.items()):
        if len(libs) > 1:
            print('note   values    %s in %d footprints: %s' % (v, len(libs), ', '.join(sorted(libs))))
    by_part = collections.defaultdict(set)
    for f in parts:
        by_part[(f['props'].get('Value', ''), f['lib'].split(':')[-1])].add(f['props']['LCSC'])
    for (v, lib), lcsc in sorted(by_part.items()):
        if len(lcsc) > 1:
            print('note   values    %s in %s with %d LCSC numbers: %s' % (v, lib, len(lcsc), ', '.join(sorted(lcsc))))
    if remote:
        print('note   remote    no local datasheet: %s' % ' '.join(sorted(remote)))
    print('summary: %d BOM lines, %d assembled parts; ' % (len({f['props']['LCSC'] for f in parts}), len(parts))
          + ', '.join('%s %d' % (c, errors[c]) for c in ('mounting', 'attr', 'lcsc', 'datasheet')))
    sys.exit(1 if sum(errors.values()) else 0)


if __name__ == '__main__':
    main()
