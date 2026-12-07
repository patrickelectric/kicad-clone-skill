"""pcb_fill.py <board.kicad_pcb> <out.kicad_pcb>: fill every zone and save the filled copy.  Needs pcbnew:
run it with scripts/pcbnew/kicad-python.sh.

kicad-cli has no zone fill command (DRC refills only in memory).  Fill a copy that sits beside the project's
.kicad_pro and .kicad_dru under the same base name, or the fill uses the default rules.  The filled copy is
what the fill views and the pour checks read; never write it over the project board."""
import sys

if len(sys.argv) != 3 or sys.argv[1] in ('-h', '--help'):
    print(__doc__)
    sys.exit(0 if len(sys.argv) > 1 and sys.argv[1] in ('-h', '--help') else 2)
import pcbnew  # noqa: E402

b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
print('filled %d zones into %s' % (len(b.Zones()), sys.argv[2]))
