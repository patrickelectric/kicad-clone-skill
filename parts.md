# Parts

Every part is a KiCad library part that JLC can assemble from stock, at a sane price, reusing what the BOM
already holds.

## Libraries

- Symbols, footprints and 3D models come from the KiCad libraries. Never draw a symbol or footprint by hand.
- A KiCad footprint may be changed only for paste or mask (a paste window removed for a thermal via, say), never
  for its copper. Save the copy in the `project` library (`lib/project`) under a name that says what changed, and
  point the part at it; the KiCad original stays untouched. `jlc` holds only easyeda2kicad imports.
- Look for a KiCad footprint from the part's own maker first. Only when KiCad has no footprint that fits the
  part (a land pattern from another maker does not fit), import it from JLC/EasyEDA, one part at a time:

  ```sh
  uvx easyeda2kicad --full --lcsc_id=<C...> --output <absolute path>/lib/jlc --project-relative
  ```

- Fix what `easyeda2kicad` gets wrong before using the part:
  - it adds its own `LCSC Part` field beside `LCSC`, and the BOM export can pick the stale one: delete it;
  - it can mark an SMD footprint as through-hole or as nothing, and the part then falls out of the position file:
    set the attribute to SMD;
  - its silkscreen and courtyard can run over pads: fix the footprint;
  - JLC symbols mark their pins `unspecified`, which makes ERC report `pin_not_driven` against a KiCad input pin
    on the same net: exclude it with a comment (schematic.md).
- Check a KiCad footprint against the design rules before using it: some variants grow the corner pads
  (`LayoutBorder`), and fine-pitch LGA or WLP land patterns can leave less copper gap than the rules allow. When
  the land pattern is right and the gap is JLC's bare minimum, add a narrow `.kicad_dru` exception with the reason
  (production.md), never a looser global rule.
- KiCad courtyards follow IPC and are larger than the EasyEDA ones. Chip-scale parts (WLP, CSP) can have
  courtyards three times the body: check before putting a cap beside one.

## JLC availability

- Every assembled part has an `LCSC` field with the C number. Check the part on JLC's own parts library, with
  stock: a part only LCSC lists may not be assemblable, and LCSC stock is not JLC stock.
- Read the "PCBA type" on the part page. One "Standard only" part (most LGA and WLP sensors, every 0201) puts the
  whole order on Standard PCBA, which sets the fee model (cost.md). Know this before choosing the rest.
- Prefer Basic parts, then Preferred Extended, then Extended, and keep the number of unique Extended parts low. On
  Standard PCBA every unique line pays the same feeder fee, so the library tier mostly matters for stock and
  price; on Economic every Extended line pays more.
- Among parts that do the job, pick the cheaper one at the order quantity, and say what an expensive part costs
  when you propose it. The MCU and the parts the design is built around are the user's call.
- Prefer parts with deep stock over the last few hundred on the reel. A part JLC has to source globally takes 9
  to 20 business days, has a minimum order and can't be cancelled.

## Choosing values and packages

- Before adding a value or a package, reuse one already in the BOM:
  `kicad-cli sch export bom --group-by 'Value,Footprint,LCSC' -o bom.csv <root>.kicad_sch`. A new line pays a
  feeder fee on every order.
- One value, one part: the same capacitance or resistance never sits in two packages or two part numbers. Use
  `house.parts.passive_package`, and a second size only where power, voltage or room forces it.
- Pick ratios from values already on the board: a regulator divider or a pull-up can often use resistors the BOM
  has.
- Keep a value the datasheet sets: crystal load caps, regulator feedback and compensation, reset and timing parts,
  current-sense resistors, sensor support caps.
- Check MLCC DC-bias derating when merging capacitor values: small low-voltage packages lose most of their
  capacitance at the rail voltage.
- When the choice is free, prefer the part without JLC's X-ray flag (part page, `jlc_cost` prints it): a flagged
  part pays X-ray on every board (`jlc.xray`). The flag is per part number, not per package.
- Keep the parts on one side when the board allows it: one SMD part on the bottom pays a second setup and stencil.

## Connectors, switches, jumpers

- Ports of the same kind use the same connector family. Check the contact rating against the current the port
  carries.
- Ports of one family share the entry direction (top or side). Check it on the datasheet drawing and on the 3D
  model: LCSC descriptions can be wrong.
- A connector, switch or LED takes the name of what it does (USB, CAN, SERIAL, BOOT), not `Jn`, `SWn` or `Dn`.
- Parts soldered by hand (pin headers JLC would charge THT for, mounting holes, solder jumpers, test points) have
  no `LCSC` field. JLC leaves them out and they don't count as an assembled side.
- Solder jumpers keep the solder-jumper symbol on the `house.parts.solder_jumper_footprint` footprint, with no
  `LCSC` field, and are bridged by hand.
- Mounting holes use the KiCad `MountingHole` footprints with a pad, so the exposed copper ring round the hole
  stays inside `house.pcb.mounting_ring` (`scripts/pcb_fab.py` checks it). Use the `_Pad_TopBottom` variant
  where the screw head or standoff sits on both sides.

## Fields and datasheets

- Every part has a local datasheet, `${KIPRJMOD}/../datasheet/<MPN>_datasheet.pdf`, committed with its own
  `datasheet: Add <MPN>` commit. A series datasheet is copied once per MPN. A part removed from the design takes
  its datasheet with it.
- The `Footprint` field of every symbol matches the footprint on the board, or the parity check fails.
- The footprint keeps the part's fields (`LCSC`, `MPN`, `Datasheet`, `FT Rotation Offset`, `FT Position Offset`),
  matching the schematic.
- Run the cost estimate (`scripts/jlc_cost.py`) after each new part.
