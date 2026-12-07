#!/bin/sh
# pcb_render.sh: plot the top and the bottom of a board to PNG, to look at placement, routing and silk.
usage() {
	cat <<'USAGE'
usage: scripts/pcb_render.sh [--dry-run] <board.kicad_pcb> <output dir> [width px] [--3d]

Plots F.Cu, F.Silkscreen, F.Courtyard and Edge.Cuts to <output dir>/front.svg, and the same B layers, mirrored as
seen from below, to back.svg, then converts both to PNG on white, <width> pixels wide (default 1800), with
rsvg-convert or ImageMagick.  With --3d it also renders front-3d.png and back-3d.png with kicad-cli pcb render.
Runs kicad-cli from the board's directory.  Writes only into <output dir>.
For a close look at one spot, crop the PNG or plot one layer: kicad-cli pcb export svg --layers In1.Cu ...
USAGE
}
dry=
[ "$1" = "-h" ] || [ "$1" = "--help" ] && { usage; exit 0; }
[ "$1" = "--dry-run" ] && { dry=1; shift; }
[ $# -ge 2 ] || { usage >&2; exit 2; }
pcb=$1; out=$2; width=1800; three=
shift 2
for a in "$@"; do case $a in --3d) three=1 ;; *) width=$a ;; esac; done
cli=${KICAD_CLI:-$(command -v kicad-cli || echo /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli)}
[ -x "$cli" ] || { echo "kicad-cli not found: set KICAD_CLI" >&2; exit 1; }
dir=$(cd "$(dirname "$pcb")" && pwd); base=$(basename "$pcb")
case $out in /*) ;; *) out=$(pwd)/$out ;; esac
run() { if [ -n "$dry" ]; then echo "$*"; else "$@" >/dev/null || exit 1; fi; }
[ -n "$dry" ] || mkdir -p "$out"
cd "$dir" || exit 1
run "$cli" pcb export svg --layers F.Cu,F.Silkscreen,F.Courtyard,Edge.Cuts --mode-single --fit-page-to-board \
	--exclude-drawing-sheet -o "$out/front.svg" "$base"
run "$cli" pcb export svg --layers B.Cu,B.Silkscreen,B.Courtyard,Edge.Cuts --mode-single --fit-page-to-board \
	--exclude-drawing-sheet --mirror -o "$out/back.svg" "$base"
if [ -n "$three" ]; then
	run "$cli" pcb render --side top --background opaque -o "$out/front-3d.png" "$base"
	run "$cli" pcb render --side bottom --background opaque -o "$out/back-3d.png" "$base"
fi
[ -n "$dry" ] && exit 0
for s in front back; do
	if command -v rsvg-convert >/dev/null; then
		rsvg-convert -w "$width" -b white "$out/$s.svg" -o "$out/$s.png"
	elif command -v magick >/dev/null; then
		magick -background white -density 600 "$out/$s.svg" -resize "${width}x" -flatten "$out/$s.png"
	else
		echo "no rsvg-convert or ImageMagick: kept $out/$s.svg"; continue
	fi
	echo "$out/$s.png"
done
[ -n "$three" ] && echo "$out/front-3d.png" && echo "$out/back-3d.png"
exit 0
