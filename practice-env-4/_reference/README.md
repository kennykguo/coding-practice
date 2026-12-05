# _reference (spoilers)

- `ref_NN.py`: a reference solution for each problem. `BUG = "<name>"` switches on one seeded bug from its
  `BUGS` list. `check.py` runs your tests against each one: a good test file fails on every bug.
- `checks.py`: the hidden checks that `check.py` and `repo-drill/check_repo.py` run. Each check builds its
  own fixture in a temporary directory and tests a property from the problem's Decisions.

Open these only after a rep, and read the reference for one thing at a time: the digest layout, the diff
recursion, the undo log.
