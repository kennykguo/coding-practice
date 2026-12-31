# Key: Evaluation runs

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
- scale, how many, volume, suite | 20 suites. A suite has 500 to 5,000 tasks. About 200 evaluation runs a day.
- task, what is, how long, duration | A task: give the model a prompt, let it act for many steps in a sandbox, then run a checker. 1 to 30 minutes.
- gpu, model, inference, serve | The checkpoint must be loaded on GPUs first. Loading takes about 5 minutes. One loaded model can serve many tasks at once.
- fleet, capacity, shared, training | 400 GPUs shared with training. Training has most of them. Evaluation gets what is left, and can be preempted.
- priority, urgent, deadline, who first | A release decision evaluation is urgent. Nightly sweeps are not.
- result, partial, progress, report | Researchers want partial results while it runs, and a final score they can trust.
- determin, reproduc, flaky, variance | Some tasks are flaky. Scores must be comparable between checkpoints.
- fail, retry, infra | A task that failed because of infrastructure must not count as a model failure.
- cache, rerun, same checkpoint | The same checkpoint on the same suite version should not be computed twice.
- cancel, stop | Yes, and a newer checkpoint often makes an older run pointless.

## Requirements
1. A run always ends with a complete, trustworthy score: every task has a result, and infrastructure
   failures are retried, not scored as wrong.
2. GPUs are scarce and preemptible: share loaded models, survive preemption without losing finished tasks.
3. Urgent runs go first. Partial results are visible.

## Estimates
- 200 runs/day × 2,000 tasks = 400,000 tasks/day ≈ 5/s. Mean 10 minutes → ~3,000 tasks in flight.
- Each task makes ~30 model calls → 150 calls/s to model servers. One GPU group serves maybe 20 calls/s →
  the GPUs, not the sandboxes, are the bottleneck.
- Loading a checkpoint costs 5 GPU-minutes × number of GPUs. Do it once per run, not once per task.

## Design
```
researcher ─▶ EVAL API ─▶ RUN STORE (run, task rows) ◀─ ORCHESTRATOR (one workflow per run)
                                   ▲                         │ 1. lease GPUs, load checkpoint
                             TASK WORKERS (pull)             │ 2. fan out tasks
                              │        │                     │ 3. fan in, aggregate
                        SANDBOXES   MODEL SERVERS (loaded checkpoint, batched) ◀─ GPU SCHEDULER
                              └─▶ RESULT STORE (per task, content-addressed) ─▶ dashboard
```
- Two levels: a **run** (parent) fans out to **tasks** (children). Parent state is derived from the children.
- Task result key: `hash(checkpoint id, suite version, task id, seed, harness version)`. Same key = reuse.
- Model serving is a separate pool. A run leases a model deployment, tasks call it. Several runs of the
  same checkpoint share one deployment.
- Task worker: claim task (lease), start sandbox, loop model calls, run checker **outside** the sandbox,
  write the result with a conditional write, release.
- Priorities: queues per priority class, with a guaranteed minimum for the low class so it does not starve.

## One request end to end
1. `start_run(checkpoint, suite, priority, key)`. Rows: 1 run, 2,000 tasks. Tasks with a cached result are
   marked DONE at once.
2. Orchestrator asks the GPU scheduler for a deployment of this checkpoint. Waits 5 minutes for load.
3. Tasks become claimable. Workers pull by priority, run them, write results.
4. Dashboard reads counts from the task rows: 1,240 of 2,000 done, score so far, with the number missing.
5. All tasks DONE or FAILED-final → orchestrator aggregates, writes the final score, releases the deployment.

## Failure drill
- GPUs preempted by training mid-run → model calls fail as *infrastructure* errors. Tasks in flight go
  back to PENDING without using an attempt. Finished tasks are in the result store. The run waits for a
  new deployment and continues.
- Task worker dies → lease expires, the task is retried. The sandbox is thrown away. Tasks are pure, so a
  retry is safe.
- Checker crashes → infrastructure failure, retry. Model produced a wrong answer → real result, no retry.
- Flaky task → run each task k times or with fixed seeds, and report variance. Mark known-flaky tasks in
  the suite version.
- Orchestrator dies between fan-out and fan-in → the state is in the rows. A new orchestrator reads them.
  Fan-out is idempotent because task ids are deterministic (`run_id/task_id`).
- 3 tasks never finish → per-task attempt limit, then FAILED-final with a reason. The final score reports
  "1,997 of 2,000" and does not hide it.
- A newer checkpoint arrives → cancel the old run: mark the run CANCELLED, workers see it at the next
  heartbeat.

## Curveballs
- [15] Loading the model takes five minutes. Do you do that for every task?
- [21] Training takes your GPUs away in the middle of a run. What happens to the 600 tasks in flight?
- [26] The score says 71 percent. Yesterday's run of the same checkpoint said 69. Why, and what do you do?
- [32] A nightly sweep of 40 runs is in the queue and a release evaluation arrives. Walk me through it.
- [37] The orchestrator process dies right after it created half of the task rows.

## Rubric
- Stated 2 or 3 key requirements early
- Estimated tasks in flight and found that GPUs are the bottleneck
- Parent run and child tasks, with fan-out and fan-in
- Load the checkpoint once and share it
- Separated infrastructure failure from model failure
- Task results keyed by content, so reruns and resumes are free
- Lease and retry for tasks, and tasks are pure
- Preemption handled without losing finished work
- Deterministic task ids, so fan-out is idempotent
- Priorities with protection against starvation
- Partial results and an honest final score
- Traced one run end to end
- Asked before assuming, and took the nudges
