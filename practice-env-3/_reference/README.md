# SPOILERS

Don't open these until you've finished a problem.

| File | What it is |
|------|------------|
| `reference.py` | One reference solution per problem, with a short comment on the idea |
| `brute.py` | Slow, obviously correct versions, used to check `reference.py` |
| `realtime_event_loop.py` | Answers to the 01 follow-ups: real clock, early wake-up, worker pool, overrun |
| `gen.py` | Builds every `tests.json.gz`. Asserts the README examples and checks small cases with `brute.py` |

Run the reference through the judge: `python3 judge.py 01 --solution _reference/reference.py`
(from `practice-env-3/`). Rebuild the tests: `python3 _reference/gen.py`.
