# Workflow

How a board project is laid out, how the user reviews it, how the work gets committed, and the KiCad traps that
cost time.

## New board repository

One git repository per board. The KiCad project sits in a subfolder named after the board, with the datasheets
and the scripts beside it:

```
<board>/
├── AGENTS.md                 board facts and the pointer to this skill (templates/AGENTS.md)
├── README.md
├── .gitignore                templates/gitignore
├── datasheet/<MPN>_datasheet.pdf
└── <board>/
    ├── <board>.kicad_pro / .kicad_sch / .kicad_pcb
    ├── <board>.kicad_dru     templates/jlc.kicad_dru
    ├── circuit.kicad_sch     the circuit, under an overview root page (schematic.md)
    ├── fabrication-toolkit-options.json
    ├── lib/jlc/              footprints imported with easyeda2kicad, only for parts KiCad lacks
    ├── lib/project/          KiCad footprints we changed (paste or mask only), under their own names
    ├── fp-lib-table, sym-lib-table
    └── production/           Fabrication Toolkit output, committed
```

1. Start the repository with an empty `README.md` as the first commit, then one `Add first
   version` commit per file.
2. Copy `templates/AGENTS.md` and fill in the board facts; copy `templates/gitignore` to `.gitignore`.
3. Create the KiCad project, close KiCad, then run `scripts/jlc_setup.py <board>/<board>.kicad_pro` with the
   `--class` families the board has. It writes the design rules, the size presets, the net classes with their
   colours and the `.kicad_dru`. Add the net class patterns for the board's nets in KiCad.
4. Decide the overview front page now: the root sheet holds the overview, the circuit goes in a sub-sheet from
   the start. Moving it later renames every local net in the board, the `.kicad_pro`, the gerbers and the IPC
   netlist.
5. Install the Fabrication Toolkit plugin in KiCad and copy `templates/fabrication-toolkit-options.json`.

Run the scripts of this skill by path (`<path-to-skill>/scripts/pcb_tracks.py ...`), or
copy the ones the board needs into its own `scripts/`, keeping `kicad_sexpr.py` and `profile.toml` (one level up)
beside them.

## Working copies

- Never edit the project files while you experiment. Work in a scratch folder on numbered snapshots (`u1`, `u2`,
  ...), each a full copy of the project folder, so DRC finds the rules and the libraries.
- A board copied for a check or a baseline takes the `.kicad_pro` and `.kicad_dru` along under the same base
  name. Without them a zone fill uses default rules, and pours, pockets and necks change for no reason.
- Write a snapshot back only when KiCad is closed and the board is the one you started from:

  ```sh
  test ! -e '~<b>.kicad_pcb.lck' && test ! -e '~<b>.kicad_sch.lck' && cmp -s <b>.kicad_pcb <base> && cp <new> <b>.kicad_pcb
  ```

  The `cmp` proves the user did not save a new version since you last looked.
- Only the project manager open (only the `.kicad_pro` lock) is safe for the board, schematic and rule files,
  never for the `.kicad_pro`: the project manager holds its own copy and writes it back on close. Ask for KiCad
  to be closed before changing the `.kicad_pro`, and after the user reopens and saves, read it again to confirm the
  values survived. An open session also keeps stale library tables: new footprints show as not found until the
  project is reopened.

## Review loop

The user reviews by hand. They open the board in KiCad, move a track, a via or a part, close the editor and ask
what they did.

- **"Check what I did (and why)"**: diff their board against the last commit (`scripts/pcb_diff.py
  HEAD:<pcb> <pcb>`), explain what changed and the reason behind it in a few lines, and stop. Don't fold the
  lesson anywhere until they ask.
- **"Update AGENTS.md, the scripts and the PCB"**: write the principle into the rules in generic words (no
  references, nets, values or paths of the board), make a check catch it, sweep the whole board for the same
  fault, fix every case, and list what changed.
- When the user is right that something you did was wrong, say so plainly and fix it. When their edit breaks a rule (a
  DRC error, a starved thermal), say that too, with the evidence, and offer options.
- When something can't be fixed, name the copper that blocks it. "Not possible" is not an answer.
- A rule you made up has no weight against their edit. If a rule in these files turns out to be your own
  extrapolation with no technical basis, replace it.
- Placement is approved before any routing starts.
- Answer short and plain, in the language the user wrote in. End with what was not checked.

## Commits

Commit messages follow these rules: path scope, capitalized imperative verb, `git commit -s`, no Claude or
Co-authored-by trailer, one logical change per commit. Commit only when asked. In a board repository the scope is
the file's path and kind:

```
<board>: sch: Add USB ESD protection
<board>: pcb: Place the USB ESD protection
<board>: production: Regenerate the fabrication files
<board>: kicad_pro: Add the supply rail to the Power netclass
<board>: kicad_dru: Allow the 0.15 mm pad gap of the WLP land pattern
datasheet: Add <MPN>
AGENTS: Check the CPL of new parts against the JLC footprint
scripts: <name>: Add first version
```

- A change that touches both sides is a series: `sch` first, then `kicad_pro` or `kicad_dru` if the rules
  follow, then `pcb`, then `production`. Each one stands alone.
- A swapped part also adds the new datasheet and removes the old one, each its own commit.
- When a fix teaches a rule, the rule commit (`AGENTS: ...`, or this skill) goes right after the board commit
  that motivated it, in the same series, so the history shows the fix and the reason side by side.
- The user's hand edit is its own commit; your follow-up fixes go in the next one. Copy their board into the working
  tree and commit it normally.
- **Commit what the working tree holds.** Never build a commit through the index alone (`git hash-object`,
  `git update-index`): the working tree then differs from HEAD, and the next save in KiCad writes the old file
  back or gets committed by mistake.

## KiCad and kicad-cli traps

- `kicad-cli sch erc` and `pcb drc` exit 5 when they find violations. 0 and 5 both mean it ran: read the report.
- Run `kicad-cli` from the project directory. A copy elsewhere misses the project libraries and ERC reports
  `lib_symbol_issues`. A `git archive` export of an old revision needs `lib/` beside it (a symlink works).
- kicad-cli has no zone fill command; DRC with `--refill-zones` fills in memory only. To look at the real fill,
  fill a copy with `scripts/pcbnew/pcb_fill.py`.
- KiCad writes `127`, not `127.0`. A script that rewrites coordinates rounds to 4 decimals and drops a trailing
  `.0`, or every save churns the diff.
- Snapping to a 1.27 mm grid with `ceil` needs a tolerance (`ceil((v - 0.01) / 1.27)`), or a second run moves
  things again. Every writing script needs a `--dry-run` that comes back clean after the real run.
- Parse KiCad files by bracket matching, never with a regex on indentation: some tools leave `lib_symbols`
  closed with spaces, and the pattern swallows the next item.
- A custom page is `(paper "User" W H)`; standard names are fixed sizes, and portrait is a flag.
- ERC exclusion keys hold a position. Moving the excluded pin (a block shift, a compaction) brings the violation
  back silently: run `scripts/erc_exclusions.py`.
- The SVG plotter writes some texts twice on the same spot, names the files `<root>-<Sheet name>.svg`, and carries
  a dash style over to the shapes plotted after a dashed one. Check doubtful pages in eeschema.
- KiCad 10 writes net names in tracks and pads; KiCad 9 and older write net codes with a net table. The scripts
  read both.
- `pcbnew` from a script prints `assert "traits" failed ... create wxApp` and swig noise: not an error.
  `scripts/pcbnew/kicad-python.sh` filters it.
- In `pcbnew` scripts, `LoadBoard` can return `None` inside a longer script: load one board per process. Never
  compare SWIG wrappers with `is` (compare `m_Uuid.AsString()` or the reference), and keep a `SHAPE_POLY_SET`
  alive while you use outlines taken from it, or it segfaults.
- `easyeda2kicad` rate-limits bursts with a 403: fetch one part at a time and stop on the first 403. It needs an
  absolute `--output` path.
- The uv shebang needs an `env` that takes `-S`: macOS has it, Linux since coreutils 8.30.
