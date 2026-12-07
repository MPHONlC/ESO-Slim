#!/usr/bin/env bash
#
# The Elder Scrolls Online - Slim (macOS)
# By APHONIC
#
# Double-click it, or run: bash eso-slim.command          (add --help for the options)

HERE="$(cd "$(dirname "$0")" && pwd)"
if [ ! -f "$HERE/eso-slim.py" ]; then
    echo "eso-slim.py is missing. Unzip the whole folder first, then run this again."
    read -r -p "Press Enter to close." _
    exit 1
fi
if ! /usr/bin/python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then
    echo "ESO Slim needs Python 3.8 or newer. Run: xcode-select --install"
    read -r -p "Press Enter to close." _
    exit 1
fi
/usr/bin/python3 -I "$HERE/eso-slim.py" "$@"
status=$?
read -r -p "Press Enter to close." _
exit $status
