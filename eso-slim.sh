#!/usr/bin/env bash
#
# The Elder Scrolls Online - Slim (Linux / Steam Deck)
# By APHONIC
#
# Run it with: bash eso-slim.sh          (add --help for the options)

HERE="$(cd "$(dirname "$0")" && pwd)"
if [ ! -f "$HERE/eso-slim.py" ]; then
    echo "eso-slim.py is missing. Unzip the whole folder first, then run this again." >&2
    exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
    echo "ESO Slim needs Python 3.8 or newer (python3). Install it with your package manager and run this again." >&2
    exit 1
fi
python3 -I "$HERE/eso-slim.py" "$@"
