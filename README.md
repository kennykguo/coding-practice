# coding-practice

## Practice environments

Each environment is self-contained, with its own README, problems and checker.

| Folder | What it is | Run |
|--------|------------|-----|
| [practice-env-1](practice-env-1/README.md) | Timed practice set: 12 reconstructed assessment problems with a local judge and hidden tests (Oct 2026) | `python3 practice-env-1/judge.py` |
| [practice-env-2](practice-env-2/README.md) | RTL and SystemVerilog refresher (PDF + LaTeX source), worked examples with cocotb checks, design exercises (Oct 2026) | `cd practice-env-2 && .venv/bin/python verify.py` |
| [practice-env-3](practice-env-3/README.md) | Custom practice environment (Python): event loop, cache, buffered I/O, DMA planner, trace tools (Nov 2026) | `python3 practice-env-3/judge.py` |
| [practice-env-4](practice-env-4/README.md) | Custom practice environment (Python): filesystem and hashing features in parts, self-written tests graded against seeded bugs, unfamiliar-repository drill (Dec 2026) | `python3 practice-env-4/check.py` |
| [practice-env-5](practice-env-5/README.md) | Custom practice environment (Python): eighteen problems. Thread problems (blocking queue, frame player, two periodic schedulers, task graph, thread pool, cache, ring buffer, versioned store) with a checker that finds deadlocks, graph, grid, geometry and interval problems, and a sheet of spoken questions (Dec 2026) | `python3 practice-env-5/check.py` |
| [practice-env-6](practice-env-6/README.md) | Whiteboard and pseudocode practice, no running code: system design rounds on distributed job execution and ML data pipelines, transaction pseudocode rounds, a project deep dive, concept notes, recall cards, and a mock clock that withholds requirements and interrupts (Dec 2026) | `python3 practice-env-6/mock.py list` |

## Other folders

| Folder | What it is |
|--------|------------|
| [mock-interview](mock-interview/README.md) | Interviewer prompt for running a mock interview round with an AI assistant |
| [python-practice-ide](python-practice-ide/README.md) | Voice-agent mock interview workflow: browser Python IDE that syncs your code so the AI interviewer can read it, with the workflow note in `CLAUDE.md` |
| [cheatsheet](cheatsheet/) | Python and algorithms reference (`python-review.pdf`) with retention drills |
| `Data Structures & Algorithms/` | Problem submissions, synced automatically |
| `extras/`, `test_folder/` | Small algorithm snippets in Python and C++ |
| Dated `.py` files at the top level | Older solutions to standard problems (2025–2026) |
