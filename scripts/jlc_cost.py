#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["openpyxl"]
# ///
"""jlc_cost.py <board.kicad_pcb> [boards ...]: JLCPCB Standard PCBA price estimate, read from the board (no pcbnew).

Counts the BOM lines (unique LCSC numbers), SMD joints, hidden-joint parts that need X-ray, the assembled sides
and the hand-soldered parts (no LCSC field: JLC leaves them out), then prints the assembly fees for each board
count (default 5 and 10).  Fees, X-ray tiers and the hidden-joint packages come from profile.toml
([jlc.assembly], [jlc.xray]); refresh them there.  Run the DRC parity check first, so the board fields match the
schematic.

The fees are only the PCBA charges without the parts.  The parts are most of the price (navigator-usb: 187.62 of
374.08), and JLC prices them live: export the BOM matching result from the BOM tool on the quote page (the
"Download" button, an .xlsx file even when it is named .xls) and give it with --bom.  The result is then the
whole PCBA charge, and the parts are listed by cost.  --pcb adds the PCB fabrication price for the BOM's board
count.  Other board counts scale the BOM: same unit price and same attrition, so treat them as a guide and re-quote.

X-ray comes from JLC: every part page carries an X-ray flag ("xrayFlag" in the page data) and JLC X-rays the
flagged parts, whatever the package (navigator-usb: 5 flagged parts, 5 billed; its QFN, DFN, SON and one LGA part
were not flagged).  The flags are read by LCSC number and cached in ~/.cache/kicad-clone-skill; a part
whose flag can't be read falls back to the footprint guess (profile.toml [jlc.xray]) with a warning.  JLC can
still add a part at review: the quote's X-ray fee is rate x parts x boards, so read the real count from it and
give it with --xray-count.

  jlc_cost.py board.kicad_pcb --bom jlc_bom.xls --pcb 14.00 --xray-count 5"""
import argparse
import collections
import concurrent.futures
import io
import json
import math
import os
import re
import sys
import urllib.request
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import Board, load_profile  # noqa: E402

PROFILE = load_profile()
FEE = PROFILE['jlc']['assembly']
XRAY = PROFILE['jlc']['xray']
PART_PAGE = 'https://jlcpcb.com/partdetail/%s'
XRAY_CACHE = os.path.join(os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache'),
                          'kicad-clone-skill', 'jlc_xray.json')


def hidden_joints(lib_id):
    """the footprint hides its joints under the body: a KiCad leadless or area-array library, or a hidden-joint
    package name in an imported or modified footprint library; crystals and oscillators never"""
    lib, _, name = lib_id.partition(':')
    if lib in XRAY['exclude_libraries']:
        return False
    if lib in XRAY['libraries']:
        return True
    return lib in XRAY['name_pattern_libraries'] and re.search(XRAY['name_pattern'], name) is not None


def parse_xray_flag(page):
    """the X-ray flag in the data the JLC part page embeds (escaped JSON), None when the page has none"""
    match = re.search(r'xrayFlag\\?"\s*:\s*(true|false)', page)
    return None if match is None else match.group(1) == 'true'


def fetch_xray_flag(lcsc):
    try:
        request = urllib.request.Request(PART_PAGE % lcsc, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(request, timeout=30) as response:
            return parse_xray_flag(response.read().decode('utf-8', 'replace'))
    except OSError:
        return None


def xray_flags(lcscs, fetch=True):
    """JLC's X-ray flag per LCSC number, from the cache or the part page; None where it couldn't be read"""
    try:
        with open(XRAY_CACHE) as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    missing = sorted(set(lcscs) - set(cache)) if fetch else []
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for lcsc, flag in zip(missing, pool.map(fetch_xray_flag, missing)):
            if flag is not None:
                cache[lcsc] = flag
    if missing:
        os.makedirs(os.path.dirname(XRAY_CACHE), exist_ok=True)
        with open(XRAY_CACHE, 'w') as f:
            json.dump(cache, f, indent=0, sort_keys=True)
    return {lcsc: cache.get(lcsc) for lcsc in lcscs}


def xray_fee(parts, n):
    """JLC bills the whole count at the rate of the tier the count falls in (not tier by tier)"""
    count = parts * n
    return count * next(r for top, r in XRAY['tiers'] if count <= top)


def fees(lines, joints, xray, sides, area_cm2, n, manual_joints=0, confirm=False):
    """the PCBA fees without the parts; `joints` are the board's SMD pads, JLC bills smt_billed_joint_ratio times that"""
    smt = FEE['smt_joint'] * FEE['smt_billed_joint_ratio'] * joints * n
    f = {
        'setup': FEE['setup_per_side'] * sides,
        'stencil': FEE['stencil_per_side'] * sides,
        'loading': FEE['feeder_loading_per_line'] * lines,
        'smt': smt,
        'xray': xray_fee(xray, n),
        'packing': FEE['packing_base'] + FEE['packing_per_cm2'] * area_cm2,
        'min_smt': max(0.0, FEE['min_smt_per_board'] * n - smt),
    }
    if confirm:
        f['confirm'] = FEE['confirm_parts_placement']
    if manual_joints:
        f['manual'] = FEE['hand_soldering_per_order'] + FEE['manual_joint'] * manual_joints * n
    return f


def read_bom(path):
    """the JLC BOM tool export: boards, the header total and one dict per matched line (LCSC, kind, qty, price)"""
    import openpyxl
    with open(path, 'rb') as f, warnings.catch_warnings():
        warnings.simplefilter('ignore')   # JLC's workbook has no default style
        rows = list(openpyxl.load_workbook(io.BytesIO(f.read())).worksheets[0].iter_rows(values_only=True))
    head = ' '.join(str(c) for r in rows[:4] for c in r if c)
    boards = re.search(r'Assembled Qty\W+(\d+)', head)
    total = re.search(r'Est\. Total Price\W+([\d.]+)', head)
    top = next(i for i, r in enumerate(rows) if r and r[0] == 'Designator')
    col = {str(h).strip(): i for i, h in enumerate(rows[top])}
    lcsc, kind, qty, price = (col['JLCPCB Part #'], col['Lib Type'], col['Qty'], col['Total Price ($)'])
    lines, unmatched = [], []
    for r in rows[top + 1:]:
        if not r[0]:
            continue
        if not r[lcsc] or not r[qty]:
            unmatched.append(r[0])
            continue
        lines.append({'refs': r[0], 'lcsc': r[lcsc], 'kind': r[kind], 'qty': int(r[qty]), 'price': float(r[price]),
                      'mpn': r[col['Part #']], 'category': r[col['Category']] or ''})
    if not boards:
        raise SystemExit('%s: no "PCB Assembled Qty" in the header, is this the JLC BOM tool export?' % path)
    return {'boards': int(boards.group(1)), 'header_total': float(total.group(1)) if total else None,
            'lines': lines, 'unmatched': unmatched}


def components(bom, refs_per_lcsc, n):
    """cost of the parts for n boards: the order is (parts per board x n) plus the attrition JLC added at the BOM's
    board count, at the same unit price.  Price breaks aren't in the export, so other counts are a guide.  Returns
    the total, the lines with their scaled cost and the cost of the parts ordered and not placed."""
    out, spare = [], 0.0
    for l in bom['lines']:
        need0 = refs_per_lcsc.get(l['lcsc'], 0) * bom['boards']
        extra = l['qty'] - need0 if need0 else 0
        qty = l['qty'] if n == bom['boards'] else refs_per_lcsc.get(l['lcsc'], 0) * n + max(extra, 0)
        unit = l['price'] / l['qty']
        out.append(dict(l, cost=unit * qty, ordered=qty, unit=unit, used=refs_per_lcsc.get(l['lcsc'], 0) * n))
        spare += unit * max(qty - out[-1]['used'], 0)
    return sum(l['cost'] for l in out), out, spare


def self_test():
    # fee arithmetic worked by hand from the profile values: 10 lines, 100 joints, 2 X-ray parts, one side, 10 cm2, 10 boards
    smt = FEE['smt_joint'] * FEE['smt_billed_joint_ratio'] * 100 * 10
    want = (FEE['setup_per_side'] + FEE['stencil_per_side'] + 10 * FEE['feeder_loading_per_line'] + smt
            + 20 * XRAY['tiers'][1][1] + FEE['packing_base'] + FEE['packing_per_cm2'] * 10
            + max(0.0, FEE['min_smt_per_board'] * 10 - smt))
    got = sum(fees(10, 100, 2, 1, 10, 10).values())
    assert abs(got - want) < 1e-9, (got, want)
    assert hidden_joints('Package_DFN_QFN:QFN-20-1EP_4x4mm_P0.5mm_EP2.5x2.5mm')
    assert not hidden_joints('Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
    assert hidden_joints('Package_SON:VSON-8-1EP_3x3mm_P0.65mm_EP1.65x2.4mm')
    assert not hidden_joints('Oscillator:Oscillator_SMD_SiT_PQFN-4Pin_3.2x2.5mm')
    assert not hidden_joints('Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm')
    assert hidden_joints('jlc:LGA-14_L3.0-W2.5-P0.50')
    # the flag as the part page embeds it, escaped inside a script string or plain
    assert parse_xray_flag('"moistureSensitivityLevelEn\\":\\"MSL 3\\",\\"xrayFlag\\":true,\\"componentLibraryType') is True
    assert parse_xray_flag('{"xrayFlag": false}') is False
    assert parse_xray_flag('<html>no part data</html>') is None
    # X-ray tiers apply to the whole count: 50 parts are 50 x the 11-50 rate, 51 parts are cheaper than 50
    assert xray_fee(5, 10) > xray_fee(51, 1) and abs(xray_fee(5, 10) - 50 * XRAY['tiers'][1][1]) < 1e-9
    # the 2026-12-07 navigator-usb quotes, 10 boards, 2 sides, 44 lines, 416 SMD pads, 5 X-ray parts, 17.6 cm2
    f = fees(44, 416, 5, 2, 17.6, 10)
    for k, real in (('setup', 51.50), ('stencil', 16.54), ('loading', 68.20), ('xray', 41.50), ('packing', 0.51)):
        assert abs(f[k] - real) < 0.015, (k, f[k], real)
    for name, parts, smt_real, total_real in (('quote 2', 187.62, 8.21, 374.08), ('quote 1', 204.94, 8.00, 391.19)):
        assert abs(f['smt'] - smt_real) / smt_real < 0.03, (name, f['smt'])
        t = parts + sum(f.values())
        assert abs(t - total_real) / total_real < 0.01, (name, t, total_real)
    # the BOM export reader and the scaling, on a workbook built here
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(['JLCPCB BOM Tool - BOM Matching'])
    ws.append(['BOM name：x', None, None, 'Download Time：2026-12-07 22:19:00'])
    ws.append(['PCB Assembled Qty：10', None, None, 'Est. Total Price：5.0'])
    ws.append(['Your BOM'])
    ws.append(['Designator', 'Comment', 'Footprint', 'JLCPCB Part #', 'Matches', 'Part # ', 'Manufacturer', 'Footprint',
               'Description', 'Category', 'Warning', 'JLCPCB Part #', 'Product link', 'Lib Type', 'Qty', 'Source', 'Total Price ($)'])
    ws.append(['R1,R2', '1k', '0603', '', 'x', 'RES', 'm', '0603', 'd', 'Resistors', None, 'C1', 'u', 'Basic', 30, '30 JLCPCB', 0.3])
    ws.append(['U1', 'ic', 'QFN', '', 'x', 'IC', 'm', 'QFN', 'd', 'ICs', None, 'C2', 'u', 'Extended', 10, '10 JLCPCB', 10.0])
    ws.append(['TP1', 'tp', 'tp', '', 'No matches', 'No Part Selected'])
    path = '/tmp/jlc_cost_selftest.xlsx'
    wb.save(path)
    bom = read_bom(path)
    os.remove(path)
    assert bom['boards'] == 10 and len(bom['lines']) == 2 and bom['unmatched'] == ['TP1'], bom
    refs = {'C1': 2, 'C2': 1}
    t10, _, spare10 = components(bom, refs, 10)
    t5, _, _ = components(bom, refs, 5)
    assert abs(t10 - 10.3) < 1e-9 and abs(spare10 - 0.1) < 1e-9, (t10, spare10)   # 10 spare resistors at 0.01
    assert abs(t5 - (0.01 * (10 + 10) + 5.0)) < 1e-9, t5                          # 2 x 5 + 10 spares, 5 ICs
    print('ok, $%.2f fees, quote 2 with its parts $%.2f' % (got, 187.62 + sum(f.values())))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board', nargs='?')
    ap.add_argument('boards', nargs='*', type=int, help='board counts (default 5 10, or the BOM export count)')
    ap.add_argument('--xray', default='', metavar='REF,...', help='parts JLC X-rays that the flag (or the footprint guess) misses')
    ap.add_argument('--no-xray', default='', metavar='REF,...', help='parts counted that JLC does not X-ray')
    ap.add_argument('--xray-count', type=int, metavar='N', help='X-ray parts per board JLC bills (X-ray fee / rate / boards); replaces the count')
    ap.add_argument('--offline', action='store_true', help="don't fetch X-ray flags: the cache, then the footprint guess")
    ap.add_argument('--bom', metavar='FILE', help='JLC BOM tool export (the .xls/.xlsx from the quote page): adds the parts')
    ap.add_argument('--pcb', type=float, metavar='USD', help='PCB fabrication price from the quote, for the BOM export board count')
    ap.add_argument('--confirm-placement', action='store_true', help='add the optional Confirm Parts Placement fee')
    ap.add_argument('--self-test', action='store_true', help='check the fee arithmetic and the two 2026-12-07 quotes')
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.board:
        ap.error('the board is required')
    b = Board(a.board)
    parts = [f for f in b.fps if f['props'].get('LCSC')]
    bottom = sorted(f['ref'] for f in parts if f['side'] == 'B')
    refs_per_lcsc = collections.Counter(f['props']['LCSC'] for f in parts)
    lines = len(refs_per_lcsc)
    joints = sum(1 for f in parts for p in f['pads'] if p['kind'] == 'smd' and p['num'])
    manual = sum(1 for f in parts if 'through_hole' in f['attr'] for p in f['pads'] if p['kind'] == 'thru_hole' and p['num'])
    add, drop = (set(filter(None, s.split(','))) for s in (a.xray, a.no_xray))
    flags = xray_flags(list(refs_per_lcsc), fetch=not a.offline)
    unknown = sorted(f['ref'] for f in parts if flags[f['props']['LCSC']] is None)
    if unknown:
        print('warning: no JLC X-ray flag for %s, used the footprint guess for them' % ' '.join(unknown))

    def flagged(f):
        flag = flags[f['props']['LCSC']]
        return hidden_joints(f['lib']) if flag is None else flag

    guess = sorted(f['ref'] for f in parts if (flagged(f) or f['ref'] in add) and f['ref'] not in drop)
    xray = a.xray_count if a.xray_count is not None else len(guess)
    x0, y0, x1, y1 = b.outline()
    w, h = x1 - x0, y1 - y0
    sides = 2 if bottom else 1
    bom = read_bom(a.bom) if a.bom else None
    if bom:
        lines = len(bom['lines'])
        for what, ours, theirs in (('on the board, not in the BOM export', set(refs_per_lcsc), {l['lcsc'] for l in bom['lines']}),
                                   ('in the BOM export, not on the board', {l['lcsc'] for l in bom['lines']}, set(refs_per_lcsc))):
            if ours - theirs:
                print('warning: LCSC numbers %s: %s (export is stale, or the board changed)' % (what, ' '.join(sorted(ours - theirs))))
    print('fees from profile.toml, checked %s' % PROFILE['checked'])
    print('board %.1f x %.1f mm' % (w, h))
    print('BOM lines %d, SMD joints %d (JLC bills about %.2f x that), THT joints JLC solders %d' % (
        lines, joints, FEE['smt_billed_joint_ratio'], manual))
    print('X-ray parts per board %d %s' % (xray, ('(--xray-count) flagged %d: ' % len(guess) if a.xray_count is not None else '')
                                          + ' '.join(guess)))
    print('assembled sides %d%s' % (sides, ', bottom: ' + ' '.join(bottom) if bottom else ''))
    print('hand soldered (no LCSC):', ' '.join(sorted(f['ref'] for f in b.fps if f not in parts and f['pads'])))
    if bom:
        print('BOM export: %d boards, %d lines (%d Extended, %d Basic), no part selected: %s' % (
            bom['boards'], lines, sum(l['kind'] == 'Extended' for l in bom['lines']),
            sum(l['kind'] == 'Basic' for l in bom['lines']), ' '.join(bom['unmatched']) or '-'))
        gs = [l['lcsc'] for l in bom['lines'] if 'Global Sourcing' in l['category']]
        if gs:
            print('global sourcing lines (shipping, customs and lead time may add to the quote): %s' % ' '.join(gs))
    for n in a.boards or ([bom['boards']] if bom else [5, 10]):
        f = fees(lines, joints, xray, sides, w * h / 100, n, manual, a.confirm_placement)
        t = sum(f.values())
        if not bom:
            print('%3d boards: $%.2f fees without parts and PCB ($%.2f per board)  ' % (n, t, t / n)
                  + '  '.join('%s %.2f' % kv for kv in f.items() if kv[1]))
            continue
        c, cl, spare = components(bom, refs_per_lcsc, n)
        pcb = a.pcb if a.pcb is not None and n == bom['boards'] else None
        print('%3d boards%s: PCBA $%.2f = parts %.2f + fees %.2f; %s$%.2f per board' % (
            n, '' if n == bom['boards'] else ' (BOM scaled)', c + t, c, t,
            'with PCB $%.2f total $%.2f, ' % (pcb, c + t + pcb) if pcb is not None else 'PCB not given, ', (c + t + (pcb or 0)) / n))
        print('     fees: ' + '  '.join('%s %.2f' % kv for kv in f.items() if kv[1]))
        print('     parts ordered and not placed: $%.2f (attrition and minimum quantities)' % spare)
        cum = 0.0
        print('     costliest parts (cost, ordered, unit, line):')
        for l in sorted(cl, key=lambda l: -l['cost'])[:10]:
            cum += l['cost']
            print('       %7.2f  %4d x %7.4f  %s %-8s %s %s (running %.0f%% of the parts)' % (
                l['cost'], l['ordered'], l['unit'], l['lcsc'], l['kind'], l['mpn'], l['refs'][:24], 100 * cum / c))


if __name__ == '__main__':
    main()
