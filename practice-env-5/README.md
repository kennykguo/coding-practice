# practice-env-5: python practice ide

browser-based python editor for interview practice. runs cpython 3.12 (pyodide 0.26.4) fully client-side; no server, no internet needed after load.

## run locally

browsers block wasm/worker loading from `file://`, so serve the folder:

```bash
python3 -m http.server 8000
# open http://localhost:8000
```

## deploy

static files only; any static file host works. point it at this folder as the site root.

## features

- run: cmd/ctrl+enter. stop: kills the python worker (handles infinite loops) and restarts it.
- presets: two sum, valid parentheses, lru cache, top k frequent, merge intervals, stdin example. each has `check(name, got, want)` asserts.
- stdin box: each line is returned by one `input()` call.
- interview timer: count-up, turns orange at 45 min.
- drafts, stdin and timer saved in localStorage.

## layout

```
index.html              page + all app logic
cm/                     codemirror 5.65.16 (editor, python mode, bracket/comment addons)
py/pyodide.js           pyodide loader
py/pyodide.asm.js       emscripten glue
py/pyodide.asm.wasm     cpython compiled to wasm
py/python_stdlib.wasm   python stdlib zip (renamed from .zip; passed via loadPyodide stdLibURL)
py/pyodide-lock.json    package index (only needed for non-stdlib imports)
```

## notes

- stdlib only. `numpy` etc. would try to download from `py/` and fail unless you add those wheels from the pyodide release.
- python runs in a web worker built from a blob url. if workers are blocked, it falls back to the main thread (stop button disabled in that mode).
