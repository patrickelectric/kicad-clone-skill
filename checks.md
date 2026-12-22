# Checks

Every check, the script that runs it, and what must come out. Run the schematic checks after every schematic
change and the PCB checks after every board change, on a working copy (workflow.md). A check that fires stays in
the report until it is fixed or the user accepts it with a reason.

## Schematic

| Check | Command | Pass |
|---|---|---|
| Netlist unchanged by a layout change | `scripts/netlist_compare.py <rev>:<root> <root>` | same parts, same `(ref, pin)` per net |
| ERC | `kicad-cli sch erc --severity-all` from the project directory | no new violation type |
| ERC exclusions on their pins | `scripts/erc_exclusions.py --dry-run <root>` | every key on its pin |
| Text overlaps | `scripts/sch_text_overlap.py <root>` | 0 touches; `check_schematic_legibility` too with the KiCad MCP server |
| Blocks and gaps | `scripts/sch_blocks.py <sheet>` | every item in one frame, gaps ≥ `block_min_gap`, nothing in the title block corner |
| Compaction | `scripts/sch_compact.py --dry-run <sheet>` (with its `--layout`) | nothing to move |
| Look | `scripts/sch_render.sh <root> <dir>`, then each PNG and eeschema | balanced, nothing hidden, the bottom-right title block clear |

Details are in [schematic.md](schematic.md#checks).

## PCB

A board copied elsewhere for a check or a baseline takes the project's `.kicad_pro` and `.kicad_dru` along,
under the same base name. Without them a zone fill uses the default rules, and pours, pockets and necks change
for no reason.

| Check | Command | Pass |
|---|---|---|
| DRC and parity | `scripts/pcb_drc.py <board>` | 0 copper, 0 unconnected, 0 parity; warnings read and listed (`lib_footprint_mismatch` from silk moved to `User.Drawings` is accepted, production.md) |
| JLC and house rules | `scripts/pcb_fab.py <board>` | 0 errors; notes read |
| Off-45 segments | `scripts/pcb_tracks.py --check off45` | 0 |
| 90° and acute corners | `scripts/pcb_tracks.py --check corners` | 0, or each one explained |
| Ts | `scripts/pcb_tracks.py --check tees` | 0 |
| Wedges at junctions | `scripts/pcb_tracks.py --check acute` | 0 |
| Jogs | `scripts/pcb_tracks.py --check jogs` | only forced pin-to-via offsets |
| Pads clipped by a track edge | `scripts/pcb_pads.py --check graze` | 0 |
| Tracks dropped on a pad side | `scripts/pcb_pads.py --check ends` | 0, or each one explained |
| Via size | `scripts/pcb_vias.py --check size` | 0 |
| Via in pad | `scripts/pcb_vias.py --check in_pad` | 0 |
| Via in a plane gap | `scripts/pcb_vias.py --check plane_gap` | 0; reads zone outlines, so with overlapping zones check a filled plot too |
| Track over a via off centre | `scripts/pcb_vias.py --check off_centre` | 0 |
| Via too close to a bend | `scripts/pcb_vias.py --check near_bend` | 0 |
| Empty GND pockets | `scripts/pcbnew/pcb_pockets.py <board>` | no pocket with a via spot |
| What a hand edit changed | `scripts/pcb_diff.py HEAD:<board> <board>` | only what was meant |
| Look | `scripts/pcb_render.sh <board> <dir>` (`--3d`) | |
| Cost | `scripts/jlc_cost.py <board> 5 10` | no surprise against the last estimate |

Run without `--check`, each script runs all its checks.

## By eye or by hand

These have no script. Do them on the renders and the filled board (`scripts/pcbnew/pcb_fill.py`):

- Every I2C device on the overview page shows its 7-bit address, and it matches the datasheet and the wiring of
  its address pins in the schematic. No two devices on one bus share an address.
- Compare the bends per net (count and total turning) with the version before: a change must not add bends it
  does not need. `scripts/pcb_diff.py --net` lists the tracks of a net that changed.
- For every branch that leaves a run to feed a pad, compare its length with the distance from the nearest other
  pad of the net on that layer, pins of the same part included. When that pad is closer, chain from it, unless
  copper of another net blocks the way. When the chain needs its via moved and the new spot makes other bends or
  skims a pad, keep the branch and say why.
- No path turning back on one layer at a pad.
- No staircase on any net: several `jogs` hits in a row on one net, or a run built from many pieces under 0.3 mm,
  is a grid or A* path left in. Look at every scripted route on the render too, and redo it as straight and 45° runs.
- No line of a group (a bus, a pair) changing its gap to its neighbour outside a bend.
- After moving or swapping a part, its reference touches no pad, no other silk and stays on the board.
- A swapped footprint lands on the JLC footprint of its LCSC number: rotation and worst pad offset
  (production.md, Placement file).
- At every via that ends a track on a poured layer, cut the filled pour round the via: two pieces reaching its
  edge mean the pour does not wrap it. Name the copper that closes the gap, and move the via where it has room.
  Vias of a pair or bus that end side by side can't open: leave them.
- A jog between a cap or resistor pad and its via is never forced until the in-line spot was checked on every
  layer and the inner tracks that block it were tried.
- No new courtyard overlaps (`pcb_drc.py` lists them among the warnings).
- When a part is swapped, compare the netlist: only the nets of that part may change.
- Regenerate the production files and compare the gerbers without their creation-date lines (production.md).

## Possible future tools

An earlier board had scripts for some of the checks above. They are not ported here; until they are,
these stay by eye:

- `fp_match`: the rotation and pad offset that put a KiCad footprint on a JLC one.
- `groups`: lines of a bus that stop keeping their gap.
- `pcb_silk`: references touching pads, other silk or the board edge.
- `turns`: paths turning back more than 90° at a pad.
- `branches`, `chain_pairs`: branches a chain from a closer pad would shorten.
- A bend count per net (count and total turning), to diff against the last commit.
- `necks`, `fences`: vias the pour doesn't wrap, and the narrowest neck that keeps a pocket empty (filled board).
- `tee_fix`, `stitch`, `pocket_fill`: writers for the T-to-Y cuts, stitching vias and pocket vias.
- `gaps`, `fillview`, `via_spot`: where stitching left holes, a picture of the real fill, and what a via at a
  point would hit.
