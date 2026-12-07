#!/bin/sh
# kicad-python.sh: run a script with the Python that ships with KiCad, the only one that has pcbnew.
usage() {
	cat <<'USAGE'
usage: scripts/pcbnew/kicad-python.sh <script.py> [args ...]

The scripts in scripts/pcbnew/ need the zone filler, which only exists in KiCad's own pcbnew module, so they
cannot run through uv.  This finds that Python: $KICAD_PYTHON, then the macOS app bundle, then a system
python3 that can import pcbnew (Linux packages install it there).  pcbnew's own noise (wxApp, swig, Debug
lines) is filtered out of stderr, and the script's exit status is kept.  Everything else in scripts/ reads the KiCad files directly; keep it that way.
USAGE
}
[ $# -ge 1 ] && [ "$1" != "-h" ] && [ "$1" != "--help" ] || { usage; [ $# -ge 1 ]; exit $?; }
for py in "$KICAD_PYTHON" \
	/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
	/usr/bin/python3 python3; do
	[ -n "$py" ] || continue
	command -v "$py" >/dev/null 2>&1 || [ -x "$py" ] || continue
	if "$py" -c 'import pcbnew' >/dev/null 2>&1; then
		err=$(mktemp) || exit 1
		"$py" "$@" 2>"$err"
		rc=$?
		grep -v 'stdpbase\|Debug\|swig\|traits\|wxApp' "$err" >&2
		rm -f "$err"
		exit $rc
	fi
done
echo "no Python with pcbnew found: install KiCad or set KICAD_PYTHON" >&2
exit 1
