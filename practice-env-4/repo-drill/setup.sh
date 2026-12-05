#!/bin/sh
# Get the practice checkout: fsspec (a filesystem interface library) at a fixed commit, plus a virtualenv with pytest.
# Run once from anywhere:  sh practice-env-4/repo-drill/setup.sh
set -e
cd "$(dirname "$0")"
COMMIT=cbf3986675db55cab89a86a5cc275a7278737cc1
if [ ! -d fsspec ]; then
    git clone --quiet https://github.com/fsspec/filesystem_spec fsspec
    git -C fsspec checkout --quiet "$COMMIT"
fi
if [ ! -d .venv ]; then
    python3 -m venv .venv
    .venv/bin/pip install --quiet -e "./fsspec[test]"
fi
.venv/bin/python -m pytest fsspec/fsspec/implementations/tests/test_memory.py -q | tail -1
echo "Ready. Activate with:  . practice-env-4/repo-drill/.venv/bin/activate"
