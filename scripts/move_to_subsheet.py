#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Move the circuit of a root sheet into a hierarchical sub-sheet, and make another sheet (an overview) the root.

KiCad always opens the root sheet first.  Moving the circuit one level down renames every local net: /X becomes
/<Name>/X.  Power symbols and global labels keep their names, and so do the auto-named Net-(...) and
unconnected-(...) nets.  This script makes the whole move, each step only where it is not done yet:

  sch  the root's items go to <file> (symbol instance paths gain the sheet uuid); the root becomes --front, or an
       empty sheet, with one sheet symbol to <file>.  A --front that was a sub-sheet of the root loses its sheet
       symbol; delete its file afterwards (git rm).  A root holding any other sheet symbol is refused.
  pcb  local nets gain the prefix, footprint paths the sheet uuid, sheetname and sheetfile follow.  No footprint,
       track or zone moves, so DRC parity stays clean.
  pro  net class patterns of local nets gain the prefix; the sheet paths in the ERC exclusion keys gain the uuid.

Close KiCad first.  Then prove the move: netlist_compare.py --strip-prefix /<Name>/ against the old revision,
ERC, DRC with --schematic-parity, and regenerate the production files (net names are in the copper gerbers and
the IPC netlist).  Run it again with --dry-run: it must report nothing left to do."""
import argparse
import os
import re
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import fmt, replace_spans, top_items  # noqa: E402

SHEET = '''	(sheet
		(at {x} {y})
		(size {w} {h})
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(fields_autoplaced yes)
		(stroke
			(width 0.1524)
			(type solid)
		)
		(fill
			(color 0 0 0 0.0000)
		)
		(uuid "{uuid}")
		(property "Sheetname" "{name}"
			(at {x} {ny} 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left bottom)
			)
		)
		(property "Sheetfile" "{file}"
			(at {x} {fy} 0)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left top)
			)
		)
		(instances
			(project "{project}"
				(path "/{root}"
					(page "{page}")
				)
			)
		)
	)
	(sheet_instances
		(path "/"
			(page "1")
		)
	)
'''


def sheets(s):
    """[(start, end, uuid, sheetfile)] of the sheet symbols of a schematic"""
    out = []
    for a, b, k in top_items(s):
        if k == 'sheet':
            t = s[a:b]
            out.append((a, b, re.search(r'\(uuid "([^"]+)"\)', t).group(1), re.search(r'\(property "Sheetfile" "([^"]+)"', t).group(1)))
    return out


def drop(s, spans):
    """remove items together with the indentation and line break in front of them"""
    out = []
    for a, b in spans:
        while a > 0 and s[a - 1] in ' \t':
            a -= 1
        out.append((a - 1 if a > 0 and s[a - 1] == '\n' else a, b, ''))
    return replace_spans(s, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('root', help='root .kicad_sch of the project (the .kicad_pcb and .kicad_pro share its name)')
    ap.add_argument('--name', required=True, help='sheet name of the new sub-sheet, e.g. Circuit')
    ap.add_argument('--file', help='file of the new sub-sheet (default: the name in lower case, .kicad_sch)')
    ap.add_argument('--paper', default='A4', help='paper of the new root when there is no --front: A4, A3, ... or "User W H" (default A4)')
    ap.add_argument('--front', help='sheet whose contents become the new root (e.g. overview.kicad_sch)')
    ap.add_argument('--at', nargs=2, type=float, default=[25.4, 25.4], metavar=('X', 'Y'), help='sheet symbol position on the new root, mm')
    ap.add_argument('--size', nargs=2, type=float, default=[50.8, 15.24], metavar=('W', 'H'), help='sheet symbol size, mm')
    ap.add_argument('--page', default='2', help='page number of the sub-sheet (default 2)')
    ap.add_argument('--sheet-uuid', help='uuid of the new sheet symbol (default: random)')
    ap.add_argument('--dry-run', action='store_true', help='report the changes, write nothing; exit 1 if there are any')
    a = ap.parse_args()
    a.file = a.file or re.sub(r'[^\w.-]+', '_', a.name.lower()) + '.kicad_sch'
    paper = '"User" ' + ' '.join(a.paper.split()[1:]) if a.paper.split()[0] == 'User' else '"%s"' % a.paper
    d = os.path.dirname(os.path.abspath(a.root))
    base = os.path.splitext(os.path.basename(a.root))[0]
    prefix = '/%s/' % a.name
    s = open(a.root).read()
    root = re.search(r'^\(kicad_sch\s+(?:\([^()]*\)\s+)*?\(uuid "([^"]+)"\)', s).group(1)
    project = re.search(r'\(project "([^"]+)"', s)
    project = project.group(1) if project else base
    writes, report = {}, []

    # sch
    done = [x for x in sheets(s) if x[3] == a.file]
    if done:
        sh = done[0][2]
        report.append('sch: %s is already the sub-sheet %s' % (a.file, sh))
    else:
        others = [x for x in sheets(s) if x[3] != (a.front and os.path.basename(a.front))]
        if others:
            raise SystemExit('the root holds other sheet symbols (%s): move those by hand' % ', '.join(x[3] for x in others))
        sh = a.sheet_uuid or str(uuid.uuid4())
        c = s
        front_sym = [(x[0], x[1]) for x in sheets(c)]
        c = drop(c, front_sym + [(x, y) for x, y, k in top_items(c) if k == 'sheet_instances'])
        c = c.replace('(uuid "%s")' % root, '(uuid "%s")' % uuid.uuid4(), 1)
        n = len(re.findall(r'\(path "/%s"' % root, c))
        c = c.replace('(path "/%s"' % root, '(path "/%s/%s"' % (root, sh))
        writes[os.path.join(d, a.file)] = c
        if a.front:
            r = open(a.front).read()
            r = re.sub(r'^(\(kicad_sch\s+(?:\([^()]*\)\s+)*?\(uuid ")[^"]+', lambda m: m.group(1) + root, r, count=1)
            r = drop(r, [(x, y) for x, y, k in top_items(r) if k == 'sheet_instances'])
        else:
            hdr = re.match(r'\(kicad_sch\s+(?:\((?:version|generator|generator_version|uuid) [^()]*\)\s+)+', s).group(0)
            r = hdr + '\t(paper %s)\n\t(lib_symbols)\n\t(embedded_fonts no)\n)\n' % paper
        x, y = a.at
        w, h = a.size
        sym = SHEET.format(x=fmt(x), y=fmt(y), w=fmt(w), h=fmt(h), uuid=sh, name=a.name, file=a.file, ny=fmt(y - 0.7116),
                           fy=fmt(y + h + 0.5846), project=project, root=root, page=a.page)
        k = r.rindex('\t(embedded_fonts') if '\t(embedded_fonts' in r else r.rindex(')')
        writes[a.root] = r[:k] + sym + r[k:]
        report.append('sch: %d symbol instances move to %s under sheet %s; the root becomes %s%s'
                      % (n, a.file, sh, a.front or 'an empty sheet', '; delete %s afterwards' % a.front if front_sym else ''))

    # pcb
    pcb = os.path.join(d, base + '.kicad_pcb')
    if os.path.exists(pcb):
        p = open(pcb).read()
        p, n1 = re.subn(r'(\(net (?:\d+ )?")/(?!%s)' % re.escape(prefix[1:]), lambda m: m.group(1) + prefix, p)
        p, n2 = re.subn(r'\(path "/(?!%s/)([0-9a-f-]{36})"\)' % sh, r'(path "/%s/\1")' % sh, p)
        p, n3 = re.subn(r'\(sheetname "/"\)', '(sheetname "%s")' % prefix, p)
        p, n4 = re.subn(r'\(sheetfile "%s"\)' % re.escape(os.path.basename(a.root)), '(sheetfile "%s")' % a.file, p)
        report.append('pcb: %d net references renamed, %d footprint paths, %d sheet names, %d sheet files' % (n1, n2, n3, n4))
        if n1 + n2 + n3 + n4:
            writes[pcb] = p

    # pro
    pro = os.path.join(d, base + '.kicad_pro')
    if os.path.exists(pro):
        t = open(pro).read()
        t, n1 = re.subn(r'("pattern": ")/(?!%s)' % re.escape(prefix[1:]), lambda m: m.group(1) + prefix, t)
        t, n2 = re.subn(r'\|/%s(?=\|)' % root, '|/%s/%s' % (root, sh), t)
        report.append('pro: %d net class patterns, %d ERC exclusion sheet paths' % (n1, n2))
        if n1 + n2:
            writes[pro] = t

    for line in report:
        print(line)
    if not writes:
        print('nothing to do')
        return
    if a.dry_run:
        print('would write: ' + ', '.join(sorted(os.path.relpath(f) for f in writes)))
        sys.exit(1)
    for f, t in writes.items():
        open(f, 'w').write(t)
        print('written', os.path.relpath(f))


if __name__ == '__main__':
    main()
