#!/bin/sh
# sch_render.sh: export every sheet of a schematic to PNG, to look at the layout.
usage() {
	cat <<'EOF'
usage: scripts/sch_render.sh [--dry-run] <root.kicad_sch> <output dir> [width px]

Exports every sheet with kicad-cli (SVG, no theme background) into <output dir> and converts each to a PNG on
a white background, <width> pixels wide (default 3600), with rsvg-convert or ImageMagick, whichever is
installed.  Without either, the SVGs are left for any viewer.  Writes only into <output dir>.

KiCad's SVG plotter carries a dash style over to the shapes plotted after a dashed one: a solid line drawn
after a dashed rectangle can come out dashed in the SVG, never in eeschema.  Check doubtful pages in eeschema.
EOF
}
dry=
[ "$1" = "-h" ] || [ "$1" = "--help" ] && { usage; exit 0; }
[ "$1" = "--dry-run" ] && { dry=1; shift; }
[ $# -ge 2 ] || { usage >&2; exit 2; }
sch=$1; out=$2; width=${3:-3600}
cli=${KICAD_CLI:-$(command -v kicad-cli || echo /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli)}
[ -x "$cli" ] || { echo "kicad-cli not found: set KICAD_CLI" >&2; exit 1; }
dir=$(cd "$(dirname "$sch")" && pwd); base=$(basename "$sch")
case $out in /*) ;; *) out=$(pwd)/$out ;; esac
if [ -n "$dry" ]; then
	echo "mkdir -p $out"
	echo "cd $dir && $cli sch export svg --no-background-color -o $out $base"
	echo "convert $out/*.svg to PNG, $width px wide"
	exit 0
fi
mkdir -p "$out"
# from the project directory, so the project libraries are found
(cd "$dir" && "$cli" sch export svg --no-background-color -o "$out" "$base") >/dev/null || exit 1
for svg in "$out"/*.svg; do
	png=${svg%.svg}.png
	if command -v rsvg-convert >/dev/null; then
		rsvg-convert -w "$width" -b white "$svg" -o "$png"
	elif command -v magick >/dev/null; then
		magick -background white -density 300 "$svg" -resize "${width}x" -flatten "$png"
	else
		echo "no rsvg-convert or ImageMagick: kept $svg"; continue
	fi
	echo "$png"
done
