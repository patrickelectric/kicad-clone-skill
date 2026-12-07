#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""jlc_cost.py <board.kicad_pcb> [boards ...]: JLCPCB Standard PCBA fee estimate, read from the board (no pcbnew).

Counts the BOM lines (unique LCSC numbers), SMD joints, hidden-joint parts that need X-ray, the assembled sides
and the hand-soldered parts (no LCSC field: JLC leaves them out), then prints the assembly fees for each board
count (default 5 and 10).  Fees, X-ray tiers and the hidden-joint packages come from profile.toml
([jlc.assembly], [jlc.xray]); refresh them there.  Parts, PCB fabrication and shipping come only from the live
quote.  Run the DRC parity check first, so the board fields match the schematic.

X-ray is a guess from the footprint (profile.toml [jlc.xray]): exposed-pad and area-array packages count,
crystals and oscillators don't.  The JLC part page says "X-ray Inspection: Required" for the parts it X-rays;
fix the guess with --xray and --no-xray.

  jlc_cost.py board.kicad_pcb 5 10 --xray U7 --no-xray U3"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import Board, load_profile  # noqa: E402

PROFILE = load_profile()
FEE = PROFILE['jlc']['assembly']
XRAY = PROFILE['jlc']['xray']


def hidden_joints(lib_id):
    """the footprint hides its joints under the body: a KiCad leadless or area-array library, or a hidden-joint
    package name in an imported or modified footprint library; crystals and oscillators never"""
    lib, _, name = lib_id.partition(':')
    if lib in XRAY['exclude_libraries']:
        return False
    if lib in XRAY['libraries']:
        return True
    return lib in XRAY['name_pattern_libraries'] and re.search(XRAY['name_pattern'], name) is not None


def fees(lines, joints, xray, sides, area_cm2, n, manual_joints=0):
    xn = xray * n
    smt = FEE['smt_joint'] * joints * n
    f = {
        'setup': FEE['setup_per_side'] * sides,
        'stencil': FEE['stencil_per_side'] * sides,
        'loading': FEE['feeder_loading_per_line'] * lines,
        'smt': smt,
        'xray': xn * next(r for top, r in XRAY['tiers'] if xn <= top),
        'packing': FEE['packing_base'] + FEE['packing_per_cm2'] * area_cm2,
        'min_smt': max(0.0, FEE['min_smt_per_board'] * n - smt),
        'confirm': FEE['confirm_parts_placement'],
    }
    if manual_joints:
        f['manual'] = FEE['hand_soldering_per_order'] + FEE['manual_joint'] * manual_joints * n
    return f


def self_test():
    # 10 lines, 100 joints, 2 X-ray parts, one side, 10 cm2, 10 boards, worked by hand from the profile values:
    want = (FEE['setup_per_side'] + FEE['stencil_per_side'] + 10 * FEE['feeder_loading_per_line']
            + FEE['smt_joint'] * 100 * 10 + 20 * XRAY['tiers'][1][1] + FEE['packing_base'] + FEE['packing_per_cm2'] * 10
            + max(0.0, FEE['min_smt_per_board'] * 10 - FEE['smt_joint'] * 1000) + FEE['confirm_parts_placement'])
    got = sum(fees(10, 100, 2, 1, 10, 10).values())
    assert abs(got - want) < 1e-9, (got, want)
    assert hidden_joints('Package_DFN_QFN:QFN-20-1EP_4x4mm_P0.5mm_EP2.5x2.5mm')
    assert not hidden_joints('Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
    assert hidden_joints('Package_SON:VSON-8-1EP_3x3mm_P0.65mm_EP1.65x2.4mm')
    assert not hidden_joints('Oscillator:Oscillator_SMD_SiT_PQFN-4Pin_3.2x2.5mm')
    assert not hidden_joints('Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm')
    assert hidden_joints('jlc:LGA-14_L3.0-W2.5-P0.50')
    print('ok, $%.2f' % got)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board', nargs='?')
    ap.add_argument('boards', nargs='*', type=int, help='board counts (default 5 10)')
    ap.add_argument('--xray', default='', metavar='REF,...', help='parts JLC X-rays that the footprint guess misses')
    ap.add_argument('--no-xray', default='', metavar='REF,...', help='parts the guess counts that JLC does not X-ray')
    ap.add_argument('--self-test', action='store_true', help='check the fee arithmetic against a hand-computed case')
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.board:
        ap.error('the board is required')
    b = Board(a.board)
    parts = [f for f in b.fps if f['props'].get('LCSC')]
    bottom = sorted(f['ref'] for f in parts if f['side'] == 'B')
    lines = len({f['props']['LCSC'] for f in parts})
    joints = sum(1 for f in parts for p in f['pads'] if p['kind'] == 'smd' and p['num'])
    manual = sum(1 for f in parts if 'through_hole' in f['attr'] for p in f['pads'] if p['kind'] == 'thru_hole' and p['num'])
    add, drop = (set(filter(None, s.split(','))) for s in (a.xray, a.no_xray))
    xray = sorted(f['ref'] for f in parts if (hidden_joints(f['lib']) or f['ref'] in add) and f['ref'] not in drop)
    x0, y0, x1, y1 = b.outline()
    w, h = x1 - x0, y1 - y0
    sides = 2 if bottom else 1
    pw, ph = PROFILE['jlc']['pcb']['panel_min']
    print('fees from profile.toml, checked %s' % PROFILE['checked'])
    print('board %.1f x %.1f mm%s' % (w, h, ' (under %dx%d: JLC adds rails or a panel)' % (pw, ph) if w < pw or h < ph else ''))
    print('BOM lines %d, SMD joints %d, THT joints JLC solders %d, X-ray parts %d %s' % (lines, joints, manual, len(xray), ' '.join(xray)))
    print('assembled sides %d%s' % (sides, ', bottom: ' + ' '.join(bottom) if bottom else ''))
    print('hand soldered (no LCSC):', ' '.join(sorted(f['ref'] for f in b.fps if f not in parts and f['pads'])))
    for n in a.boards or [5, 10]:
        f = fees(lines, joints, len(xray), sides, w * h / 100, n, manual)
        t = sum(f.values())
        print('%3d boards: $%.2f ($%.2f per board)  ' % (n, t, t / n) + '  '.join('%s %.2f' % kv for kv in f.items() if kv[1]))


if __name__ == '__main__':
    main()
