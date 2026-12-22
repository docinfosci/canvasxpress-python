#!/usr/bin/env sh
# Sets up the RStudio example on macOS and Linux (Windows: setup.bat).
#
#   1. Creates a Python environment with uv in examples/rstudio/.venv and
#      installs canvasxpress from this checkout with its rstudio and shiny extras.
#   2. Writes examples/rstudio/warming.Rproj from warming.Rproj.template,
#      pointing RStudio at that environment's Python.
#   3. Installs the R packages reticulate and rstudioapi if R is found.
#
# Usage: sh examples/rstudio/setup.sh [--python 3.13]
# Then open examples/rstudio/warming.Rproj in RStudio. Run it again at any time,
# such as after moving the checkout: it rebuilds the environment and project.
set -eu

PYTHON_VERSION=3.13
while [ $# -gt 0 ]; do
    case "$1" in
        --python) PYTHON_VERSION="$2"; shift 2 ;;
        -h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unknown option: $1 (try --help)" >&2; exit 2 ;;
    esac
done

# pwd -W gives Git Bash's Windows path (C:/...), which uv and Python need.
HERE=$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))
ROOT=$(cd "$HERE/../.." && (pwd -W 2>/dev/null || pwd))
if [ ! -f "$HERE/warming.Rproj.template" ]; then
    echo "Cannot find warming.Rproj.template beside this script in $HERE" >&2
    exit 1
fi
VENV="$HERE/.venv"
PY="$VENV/bin/python"

if ! command -v uv >/dev/null 2>&1; then
    echo "uv was not found. Install it from https://docs.astral.sh/uv/ and run this script again." >&2
    exit 1
fi

echo "== Creating the Python $PYTHON_VERSION environment in $VENV"
uv venv "$VENV" --python "$PYTHON_VERSION" --clear
if [ -x "$VENV/Scripts/python.exe" ]; then
    PY="$VENV/Scripts/python.exe"  # Git Bash on Windows
fi

if [ ! -f "$ROOT/canvasxpress/version.txt" ]; then
    echo "== Generating the package version file"
    (cd "$ROOT" && uv run --no-project --with pytz --with gitpython python build_pkg_setup.py)
fi
echo "== Installing canvasxpress[rstudio,shiny] from $ROOT"
uv pip install --python "$PY" -e "$ROOT[rstudio,shiny]"

echo "== Writing $HERE/warming.Rproj"
"$PY" -c "
import os, pathlib, platform, sys
here = pathlib.Path(sys.argv[1])
text = (here / 'warming.Rproj.template').read_text(encoding='utf-8')
text = text.replace('@PYTHON_PATH@', pathlib.Path(os.path.abspath(sys.executable)).as_posix())
text = text.replace('@PYTHON_VERSION@', platform.python_version())
(here / 'warming.Rproj').write_text(text, encoding='utf-8')
" "$HERE"

RSCRIPT=$(command -v Rscript || true)
if [ -z "$RSCRIPT" ] && [ -x /Library/Frameworks/R.framework/Resources/bin/Rscript ]; then
    RSCRIPT=/Library/Frameworks/R.framework/Resources/bin/Rscript
fi
if [ -n "$RSCRIPT" ]; then
    echo "== Checking the R packages with $RSCRIPT"
    "$RSCRIPT" "$HERE/install_r_packages.R"
else
    echo "== R was not found: install R, then run: Rscript examples/rstudio/install_r_packages.R"
fi

echo
echo "Done. Open this project in RStudio (File > Open Project...):"
echo "    $HERE/warming.Rproj"
