---
name: kicad-clone-skill
description: >-
  Design a KiCad board for JLCPCB fabrication and assembly: parts from the KiCad libraries with an LCSC
  number in JLC stock, Basic parts and one package per value to keep the
  feeder and setup fees down, schematic blocks with caps on their pins and an
  overview front page, hand-placed and scripted hand-routed copper at 45
  degrees with every corner cut, whole pours and no via in a pad, JLC limits
  plus 15 % in the design rules, geometric checks the DRC does not do, the
  Fabrication Toolkit output with the CPL rotations checked against JLC's
  footprints, a fee estimate before ordering, and a light showcase page with a
  film rendered from the board. Use when starting a new board, choosing or
  swapping parts, drawing or tidying a schematic, setting up design rules and
  net classes, placing or routing a PCB, reviewing a board, reading a hand edit
  the user made, generating production files, estimating or cutting the JLCPCB
  cost, making a web page for a board, or whenever a KiCad project is meant to
  be ordered from JLCPCB.
---

# KiCad boards for JLCPCB

Build a KiCad board, schematic and PCB, that JLCPCB can make and assemble. Most rules
here came from corrections and rules on a finished 4-layer board, with the reason next to the rule. The
rest is sound practice marked **Default**: follow it unless the board gives a reason not to, and say so when you
don't. JLCPCB only: no other fab, no other assembler.

Every number (JLC limits, fees, house sizes) lives in [profile.toml](profile.toml), with its source and the date
it was checked. The Markdown files name the key (`house.pcb.corner_cut`) rather than repeat the value. When a
JLC page changes, change the profile, not the prose.

## Always

- **Close KiCad before writing any project file.** KiCad writes its in-memory copy over the files on save and on
  close. Check for `~*.lck` right before every write; never chain the write after the check with `;`.
- **Never draw a symbol or footprint by hand.** KiCad libraries first; `easyeda2kicad` only when KiCad has no
  footprint that fits.
- **Wire parts inside a block; labels only between blocks.** A net label never stands in for a wire between two
  parts of the same block.
- **Never use an autorouter.** Every track and via is placed on purpose, by hand or in a script.
- **Never put a via in an SMD pad** (POFV is a paid option), except one thermal via in an exposed pad, placed
  where the pad has no paste so it can't wick the solder away.
- **Design rules are JLC limits times `margin`.** Never route to JLC's bare minimum.
- **Commit only what the working tree holds**, with a path scope and a capitalized imperative verb, signed off,
  one logical change per commit. Commit only when asked.
- **Every Python script runs through uv**: `#!/usr/bin/env -S uv run --script` and a PEP 723 block. Read the
  KiCad files directly or go through `kicad-cli`; only the zone filler needs `pcbnew`
  ([scripts/pcbnew/](scripts/pcbnew/)).
- **Rules stay generic.** A lesson goes into these files as a principle, never as a reference, net, value or path
  of one board. Board facts belong in the board's own `AGENTS.md`.

## Workflow

Work through the stages in order. Ask only what you can't find out yourself: stackup, board size and
outline, connectors and their positions, which parts are fixed, quantity.

| Stage | What | Read |
|---|---|---|
| 1. Set up | New repository from [templates/](templates/), `scripts/jlc_setup.py` for rules and net classes | [workflow.md](workflow.md) |
| 2. Parts | KiCad library parts, LCSC number in JLC stock, Basic first, few Extended lines, local datasheet | [parts.md](parts.md) |
| 3. Schematic | Blocks, caps on pins, GND symbols, overview front page, compact sheets, ERC | [schematic.md](schematic.md) |
| 4. Placement | Outline, connectors on the edge, ICs, decoupling on the supply path; approved before routing | [placement.md](placement.md) |
| 5. Routing | Stackup and planes, scripted hand routing at 45 degrees, pours, stitching, pockets | [routing.md](routing.md) |
| 6. Checks | DRC with parity, the geometric checks, netlist compare, renders | [checks.md](checks.md) |
| 7. Production | Fabrication Toolkit, CPL rotations against JLC's footprints, silkscreen, regenerate | [production.md](production.md) |
| 8. Cost | Fee estimate, cut BOM lines and the second side, live quote | [cost.md](cost.md), [jlc-pricing.md](jlc-pricing.md) |
| 9. Website | When asked: silk reel film of the board, one light HUD page, linked schematic and PCB viewer, published on a static site | [website.md](website.md) |

The user reviews by hand in KiCad between stages. How to read their edits, answer them and commit the result is in
[workflow.md](workflow.md#review-loop).

## Scripts

All take `--help`. The ones that write have `--dry-run`, which writes nothing and exits 1 when something would
change; after a change the dry run must report nothing. The checks exit 1 when they find something. `kicad-cli`
comes from `PATH`, the macOS app or `$KICAD_CLI`.

| Script | Does |
|---|---|
| `jlc_setup.py <pro>` | Design rules, size presets and net classes from the profile, plus the JLC `.kicad_dru` |
| `jlc_cost.py <pcb> [n ...] [--bom xls --pcb usd --xray-count n]` | JLCPCB Standard PCBA price from the board and the BOM tool export: fees, parts, PCB |
| `sch_blocks.py <sch>` | Block frames, items outside them, gaps and margins |
| `sch_compact.py <sch> --layout <json>` | Packs the blocks into rows with one gap, on a page that fits |
| `move_to_subsheet.py <root> --name <Sheet>` | Moves the circuit into a sub-sheet so a front page can be the root |
| `erc_exclusions.py <root>` | Moves ERC exclusion keys to where ERC now reports their pin |
| `netlist_compare.py <old> <new>` | Same components, nodes and net classes before and after (`REV:path` for a git revision) |
| `sch_render.sh <root> <dir>` | Every sheet to PNG on white |
| `sch_text_overlap.py <root>` | Text touching text on the plotted sheets |
| `pcb_tracks.py <pcb>` | Off-45 segments, 90 degree and acute corners, Ts, open wedges, jogs |
| `pcb_pads.py <pcb>` | Pads hanging off the side of their track, tracks ending off a pad's centre |
| `pcb_vias.py <pcb>` | Via size, via in pad, vias in a plane gap, off-centre crossings, vias near a bend |
| `pcb_fab.py <pcb>` | Mounting rings, SMD attribute, stray LCSC fields, datasheets, bottom-side and hand-soldered parts |
| `pcb_drc.py <pcb>` | Full DRC with parity, summarised |
| `pcb_diff.py <old> <new>` | What a hand edit changed: footprints, their fields and silk, tracks, vias, zones, board graphics |
| `pcb_route.py` | Library for scripted hand routing: octilinear paths, cut corners, vias |
| `pcb_render.sh <pcb> <dir>` | Top and bottom to PNG, `--3d` for renders |
| `pcbnew/pcb_pockets.py <pcb>` | Pour islands KiCad drops, with a via spot for each (KiCad's Python) |
| `pcbnew/pcb_fill.py <pcb> <out>` | Fills the zones of a copy (KiCad's Python) |

## Before finishing

- `pcb_drc.py`: 0 copper problems, 0 unconnected, 0 parity. Read the warnings and list the ones left, with why.
- `pcb_tracks.py`, `pcb_pads.py`, `pcb_vias.py`, `pcb_fab.py`, `pcb_pockets.py`: no new finding against the last
  commit. A finding that stays gets its reason, with the copper that blocks the fix named.
- ERC with no new violation type; `netlist_compare.py` against the last commit when only the layout changed.
- Production files regenerated after any board change.
- Say what was not checked.

## Additional resources

- New repository, review loop, commits, KiCad and `kicad-cli` traps: [workflow.md](workflow.md)
- Choosing parts, libraries, LCSC, connectors, solder jumpers: [parts.md](parts.md)
- Schematic drawing, blocks, overview page, sub-sheet, compaction: [schematic.md](schematic.md)
- Board outline, connectors, mounting holes, footprint swaps: [placement.md](placement.md)
- Stackup, planes, routing rules, pours, scripted routing: [routing.md](routing.md)
- Every check, what it catches and how to run it: [checks.md](checks.md)
- Fabrication Toolkit, CPL offsets, design rule files, silkscreen: [production.md](production.md)
- What drives the JLCPCB price and how to cut it: [cost.md](cost.md); fee research and sources:
  [jlc-pricing.md](jlc-pricing.md)
- Showcase page: the board film, the page, the design viewer, what keeps it light, publishing: [website.md](website.md)
- New board repository files: [templates/](templates/)
