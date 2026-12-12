#!/usr/bin/env bash
# Run the Pango vs Pillow/RAQM Persian shaping comparison on a Linux host.
# Pango cannot load on the Windows host (Smart App Control), so this runs where
# Pango is native: WSL, a Linux VM, or a Linux CI runner.
#
#   bash benchmarks/pango_compare.sh
#   bash benchmarks/pango_compare.sh --font /path/to/Vazirmatn-Regular.ttf
set -euo pipefail

cd "$(dirname "$0")/.."

missing=()
command -v pango-view >/dev/null 2>&1 || missing+=("pango-view (pango1.0-tools)")
python -c 'import PIL, PIL.features as f; raise SystemExit(0 if f.check_feature("raqm") else 1)' \
  >/dev/null 2>&1 || missing+=("Pillow with RAQM (libraqm)")

if [ "${#missing[@]}" -gt 0 ]; then
  echo "Missing: ${missing[*]}" >&2
  echo "On Debian/Ubuntu run:" >&2
  echo "  sudo apt-get install -y pango1.0-tools libpango1.0-dev libraqm0 fonts-vazirmatn" >&2
  exit 1
fi

exec python benchmarks/pango_compare.py \
  --output-dir reports \
  --json-out reports/pango-vs-raqm.json "$@"
