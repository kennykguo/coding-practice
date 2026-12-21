# 04 · Parallel Task Graph

**Priority: high. Time box: 40 min.** This is the "task order" problem (07) with the follow-up
"now run it with multiple threads".

```python
def run_all(tasks: dict, deps: dict, num_workers: int) -> list: ...
```

- `tasks` maps a task name to a function with no arguments.
- `deps[name]` is the list of tasks that must **finish** before `name` **starts**. A task without an entry
  has no dependencies. Every name in `deps` is a key of `tasks`.
- Run every task exactly one time, on `num_workers` threads. Tasks that do not depend on each other must be
  able to run at the same time. Not more than `num_workers` tasks run at the same time.
- Return the task names in the order in which they finished. `run_all` returns after all tasks are done and
  all worker threads have ended.
- If the dependencies contain a cycle, raise `ValueError` and run nothing.
- Rule for practice: use `threading` only (no `concurrent.futures`, no `queue`).

## Example

```python
deps = {"left": ["top"], "right": ["top"], "bottom": ["left", "right"]}
run_all(tasks, deps, 2)     # ["top", "left", "right", "bottom"] or ["top", "right", "left", "bottom"]
```

## Clarify first

- Is the cycle check done before anything runs?
- What must happen when a task raises an exception? (Not tested here. Have an answer.)

## Follow-ups (answer aloud)

1. Which state is shared? Which lock guards it? What does each worker wait for, and who wakes it up?
2. How does a worker know that all the work is done and it can exit? ("The ready queue is empty" is not
   enough. Why?)
3. A task fails. What do you do with the tasks that depend on it, and how do the workers stop?
4. Some tasks need a second resource (for example, 2 of 8 workers have an accelerator). What changes?
