# Cost

What drives the JLCPCB price of an assembled board and how to cut it. The fee values are in
[profile.toml](profile.toml) (`[jlc.assembly]`, `[jlc.xray]`); the research behind them, with sources and the
open questions, is in [jlc-pricing.md](jlc-pricing.md).

## Estimate

```sh
scripts/jlc_cost.py <board>/<board>.kicad_pcb 5 10
```

It reads the board and prints the BOM lines, SMD joints, X-ray parts, assembled sides, hand-soldered parts and
the assembly fees for each board count. X-ray is a guess from the footprint: check it against "X-ray Inspection:
Required" on each part's JLC page and correct it with `--xray REF,...` and `--no-xray REF,...`. Run the DRC parity check first, so the board fields match the schematic.
Parts, PCB fabrication and shipping come only from the live quote (`sources.live_quote`). Import into Brazil
multiplies the landed cost by about 1.93 to 2.0 (II 60 % plus ICMS).

## What drives the price

| Fee | Rule | Profile key |
|---|---|---|
| Feeder loading | every unique LCSC number, Basic or Extended (Standard PCBA) | `jlc.assembly.feeder_loading_per_line` |
| Setup and stencil | per side: one SMD part on the bottom pays both again | `setup_per_side`, `stencil_per_side` |
| X-ray | every part with an exposed pad or area-array pads (QFN, DFN, SON, LGA, CSP, BGA), on every board, by tier; not 4-pad crystals or oscillators | `jlc.xray.tiers` |
| SMT joints | per joint, with a minimum charge per board | `smt_joint`, `min_smt_per_board` |
| THT | only parts JLC solders: labour per order plus per joint | `hand_soldering_per_order`, `manual_joint` |
| Fab | vias under `house.pcb.via`, via-in-pad (POFV), thin tracks, ENIG, odd thickness | `jlc.via_surcharge` |
| Rails | boards under `jlc.pcb.panel_min` get rails or a panel on Standard PCBA | read the quote |

Setup, stencil and loading are paid once per order, so the cost per board almost halves from 5 to 10 boards.
Order the spares in the first order rather than a second one.

## Cutting it

Highest leverage first:

1. **BOM lines.** Merge values that don't need to differ (pull-ups, LED resistors, bulk caps), one package per
   value, one part number per function. Each line removed saves a feeder fee on every order. Calculated values
   stay (parts.md).
2. **The second side.** Moving every SMD part to the top saves a setup and a stencil. Weigh it against the board
   growing and the rerouting it takes, and say what it costs before proposing it.
3. **Hidden joints.** A leaded package instead of a QFN or LGA saves X-ray on every board, when the part allows.
4. **Standard vs Economic.** Economic is cheaper only when every part allows it (one side, no Standard-only part,
   0402 and up, IC pitch 0.4 mm and up) and few lines are Extended. A Standard-only part settles it: say so, don't
   push Economic.
5. **Fab options.** Vias at `house.pcb.via` or bigger, never POFV, HASL or OSP unless a fine-pitch part needs
   ENIG, no impedance control unless the design needs it, standard thickness and green mask.
6. **Hand-soldered parts.** Headers, jumpers and test points without an `LCSC` field cost nothing at JLC.

Present options as a table: what it saves per order, and what it costs to do (parts that move, footprints,
rerouting, a product decision). Run the estimate again after any change and update the table.

These rules put a price on a choice; they don't block it. Parts on the bottom to save room, or a value in a
second package where 0603 does not fit, are trade-offs the user decides. Once they have, list them as accepted in the
board's `AGENTS.md` and stop proposing them again.

## Before ordering

- `scripts/pcb_fab.py` clean, production files regenerated (production.md), CPL checked.
- Pick the via size option on the order form that matches the board, or the review adds a supplement.
- Check the quote's breakdown: feeder lines, X-ray count, rails or panel, and the parts that need global sourcing.
- "Confirm Parts Placement" (`jlc.assembly.confirm_parts_placement`) shows JLC's placement before assembly: check
  every polarity and rotation there.
