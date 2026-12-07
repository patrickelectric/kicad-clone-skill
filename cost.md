# Cost

What drives the JLCPCB price of an assembled board and how to cut it. The fee values are in
[profile.toml](profile.toml) (`[jlc.assembly]`, `[jlc.xray]`); the research behind them, with sources and the
open questions, is in [jlc-pricing.md](jlc-pricing.md).

## Estimate

```sh
scripts/jlc_cost.py <board>/<board>.kicad_pcb --bom jlc_bom.xls --pcb 14.00 --xray-count 5
```

Without `--bom` it prints only the PCBA fees (BOM lines, SMD joints, X-ray parts, sides, hand-soldered parts): that
is **not** the price of the order. The parts are 48 % of the navigator-usb PCBA and the PCB is more on top, so a
fees-only number reads as half the real one. Get the whole price in three steps:

1. Upload the BOM and CPL to the quote page, let the BOM tool match, and download its result (the "Download"
   button; an `.xlsx` file even when it is named `.xls`). It holds each line's unit price, the quantity JLC orders
   (attrition and minimum included) and Basic or Extended.
2. Read the PCB price and the X-ray fee off the quote's Charge Details. X-ray parts per board = fee / rate / boards
   (41.50 / 0.83 / 10 = 5). JLC decides which parts it X-rays and the part page doesn't say, so the footprint guess
   (10 parts for navigator-usb) is only a first number.
3. Run the command: parts, fees, PCB, the costliest parts and what was ordered and not placed. Other board counts
   scale the BOM at the same unit price and attrition (a guide: price breaks aren't in the export).

Import into Brazil multiplies the landed cost by about 1.93 to 2.0 (II 60 % plus ICMS). Shipping and the lead-time
options are not in the estimate. A line with a Global Sourcing category (navigator-usb: the RP2354A) can add
shipping, customs or days: check it on the quote.

Check the estimate against the quote's Charge Details line by line, not on the total, and update `profile.toml`
when one drifts: the fee page says prices follow the exchange rate (the two navigator-usb quotes billed 0.7 to 1.3 %
above it). `scripts/jlc_cost.py --self-test` rebuilds those two quotes; add the next quote to it.

## What drives the price

| Fee | Rule | Profile key |
|---|---|---|
| Parts | the BOM tool's price for every line: parts per board x boards plus the attrition and minimum JLC adds, Basic or Extended alike (no Extended fee on Standard) | `--bom` |
| Feeder loading | every unique LCSC number, Basic or Extended (Standard PCBA) | `jlc.assembly.feeder_loading_per_line` |
| Setup and stencil | per side: one SMD part on the bottom pays both again | `setup_per_side`, `stencil_per_side` |
| X-ray | parts JLC flags (exposed pad and area-array packages: QFN, DFN, SON, LGA, CSP, BGA) x boards, the whole count at the rate of its tier, so 50 parts cost more than 51 | `jlc.xray.tiers` |
| SMT joints | per joint (JLC billed about 1.2 times the pad count), with a minimum charge per board | `smt_joint`, `smt_billed_joint_ratio`, `min_smt_per_board` |
| THT | only parts JLC solders: labour per order plus per joint | `hand_soldering_per_order`, `manual_joint` |
| Fab | vias under `house.pcb.via`, via-in-pad (POFV), thin tracks, ENIG, odd thickness | `jlc.via_surcharge` |

Setup, stencil and loading are paid once per order (136.24 for navigator-usb), so the fees per board almost halve from
5 to 10 boards; the parts don't. Order the spares in the first order rather than a second one.

## Cutting it

Highest leverage first, with what each was worth on navigator-usb (10 boards, PCBA 374.08 and PCB 14.00):

1. **The costliest parts.** `jlc_cost --bom` lists them: nine ICs and connectors were 83 % of the 187.62 parts, six
   I2C sensors alone 106.02, and the three magnetometers 40. Ask for each one whether the product needs it, or a
   cheaper part does the same job. One sensor removed saves its parts plus a feeder line (1.55) and, if JLC X-rays it,
   8.30: 34 to 43 for the dearest magnetometer. Check the replacement's price and stock on the quote, not from memory.
2. **The second side.** Moving every SMD part to the top saves a setup and a stencil: 34.02 (25.75 + 8.27). Weigh it
   against the board growing and the rerouting it takes, and say what it costs before proposing it.
3. **Standard vs Economic.** One side, 0402 and up, IC pitch 0.4 mm and up, BGA pitch 0.5 mm and up, no Standard-only
   part: setup 8.18, stencil 1.53 and 3.07 per Extended line instead of 25.75 + 8.27 + 1.55 per line, about 52 less on
   navigator-usb's 24 Extended lines, at most. The two 0.4 mm WLP-4 magnetometers alone rule it out there. A
   Standard-only part settles it: say so, don't push Economic.
4. **BOM lines.** Merge values that don't need to differ (pull-ups, LED resistors, bulk caps), one package per value,
   one part number per function. Each line removed saves 1.55 on every order. Calculated values stay (parts.md).
   navigator-usb has three that were free to merge: 100 nF and 4.7 uF in 0402 and 0603, 10 k in 0402 and 0603.
5. **Hidden joints.** A leaded package instead of a QFN or LGA saves X-ray, when the part allows: 8.30 per part per
   10 boards. The tiers bill the whole count, so mind the edge: 50 parts (5 per board, 10 boards) were 41.50, 55
   parts (11 boards) would be 26.95. Count it per quote, not per part.
6. **Fab options.** Vias at `house.pcb.via` or bigger, never POFV, HASL or OSP unless a fine-pitch part needs
   ENIG, no impedance control unless the design needs it, standard thickness and green mask.
7. **Hand-soldered parts.** Headers, jumpers and test points without an `LCSC` field cost nothing at JLC.

Attrition and minimum quantities cost 3.95 here (1 %): not worth chasing.

Present options as a table: what it saves per order, and what it costs to do (parts that move, footprints,
rerouting, a product decision). Run the estimate again after any change and update the table.

These rules put a price on a choice; they don't block it. Parts on the bottom to save room, or a value in a
second package where 0603 does not fit, are trade-offs the user decides. Once they have, list them as accepted in the
board's `AGENTS.md` and stop proposing them again.

## Before ordering

- `scripts/pcb_fab.py` clean, production files regenerated (production.md), CPL checked.
- Pick the via size option on the order form that matches the board, or the review adds a supplement.
- Check the quote's breakdown against `jlc_cost --bom`: parts total, feeder lines, X-ray count (fee / rate / boards),
  SMT, PCB, and the Global Sourcing parts.
- "Confirm Parts Placement" (optional, `jlc.assembly.confirm_parts_placement`, `jlc_cost --confirm-placement`) shows JLC's placement before assembly: check
  every polarity and rotation there.
