# Key: Evaluation runs

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, written in the order of the 45 minutes. Every design decision comes after the
problem that forces it, so you can follow the reasoning without knowing the answer in advance.
`notes/02-job-execution.md` builds the same ideas more slowly. The section numbers in brackets point there.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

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

## Step 1 (minutes 0 to 5): from the answers to the requirements

The prompt says only this: researchers produce a new model checkpoint several times a day and want to know
how good it is, an evaluation is a suite of a few thousand tasks, and the evaluations run on a fleet of
GPUs.

Three words first. A **checkpoint** here is a saved version of a model at one point of its training. (In
round jobs/01 the same word meant the saved progress of a job. In this round it always means a model.) A
**suite** is a fixed list of tasks. An **evaluation run**, or just a run, is one checkpoint working
through one suite. Its result is a score: the share of the tasks that the model solved.

The prompt is not enough to design anything, so the first task is to ask. Every answer in the list above
changes the design. This table shows how:

| What you learn | What the design therefore needs |
|---|---|
| A suite has 500 to 5,000 tasks, a task takes 1 to 30 minutes, and there are about 200 runs a day | The tasks of one run must run in parallel, on many machines |
| In a task the model gets a prompt, acts for many steps in a sandbox, and then a checker runs | Every task needs a sandbox, many calls to the model, and a checker at the end |
| The checkpoint must be loaded on GPUs first, loading takes 5 minutes, and one loaded model can serve many tasks at once | Load the model once, and let all tasks of the run call the same loaded model |
| The 400 GPUs are shared with training. Evaluation gets what is left, and can be preempted | The system must survive losing its GPUs in the middle of a run, and keep the tasks that are finished |
| A release evaluation is urgent, a nightly sweep is not | An order between runs, by priority |
| Researchers want partial results while it runs, and a final score they can trust | Results stored per task as they finish, and a final score that says exactly what it is based on |
| Some tasks are flaky, and scores must be comparable between checkpoints | A way to measure the randomness and to report it |
| A task that failed because of infrastructure must not count as a model failure | Two kinds of failure that are told apart and treated differently |
| The same checkpoint on the same suite version should not be computed twice | Results stored under a key that identifies the computation |
| Users cancel, often because a newer checkpoint exists | A way to stop a run and all of its tasks |

Now reduce the table to three requirements and say them aloud:

1. A run always ends with a complete score that can be trusted. Every task has a result, and a failure of
   the infrastructure is retried and is never scored as a wrong answer.
2. GPUs are scarce and can be taken away. So loaded models are shared, and losing the GPUs does not lose
   finished tasks.
3. Urgent runs go first, and partial results are visible while a run is in progress.

Then say what you leave out: the training itself, how suites and checkers are written, and the system that
provides the sandboxes (that one is round jobs/02). These are called **non-goals**. Saying them takes ten
seconds, and it shows that you chose the scope on purpose.

## Step 2 (minutes 5 to 10): four numbers

**Why calculate anything?** To find out which part of the system limits the rest. The method is in
`notes/04-numbers.md`.

**How many tasks arrive per second?** Take 2,000 tasks as a typical suite. 200 runs × 2,000 tasks =
400,000 tasks per day. A day has 86,400 seconds. 400,000 ÷ 86,400 ≈ 4.6, so about 5 tasks per second.

**How many tasks run at the same time?** Use the rule "number in progress = arrival rate × duration". Take
10 minutes as the average task, which is 600 seconds. 5 per second × 600 seconds = 3,000 tasks in
progress. That is also 3,000 sandboxes at the same time.

**How many calls to the model per second?** A task makes about 30 calls. 5 tasks per second × 30 calls =
150 calls per second.

**How many GPUs does that need?** Assume that one loaded copy of a model, on its group of GPUs, answers
about 20 calls per second. This is an assumption, so say that it is one. 150 ÷ 20 = 7.5, so about 8 such
groups are busy all the time. And evaluation only gets the GPUs that training leaves over.

**What does loading cost?** Loading takes 5 minutes, and the GPUs do nothing useful during that time. If
the model were loaded for every task, one run would spend 2,000 × 5 minutes = 10,000 minutes on loading.
That is about 167 hours. Loaded once per run, it is 5 minutes.

**What the numbers tell you.** 3,000 sandboxes are a small number. The GPUs are what limits the system.
The part that limits the speed of the whole is called the **bottleneck**. So the design must use loaded
models well: load once, share, and never throw away finished tasks when the GPUs are taken. One more
check: if each of the 3,000 tasks in progress reports "still alive" every 10 seconds, that is 300 database
writes per second. One database handles that.

## Step 3 (minutes 10 to 20): the design, one problem at a time

Start from the simplest thing that could work: one script loads the model and goes through the tasks one
after the other. For each task it lets the model act, runs the checker and counts the passes. Then go
through the requirements. Each time one of them fails, add one part.

**3.1 One task after the other is far too slow.** 2,000 tasks × 10 minutes = 20,000 minutes. That is about
14 days for one run. So the tasks of a run must run in parallel. This gives the work two levels. The
**run** is the parent, and its **tasks** are the children. Creating the children from the parent is called
**fan-out**. Collecting their results into one score is called **fan-in**.

**3.2 A run must survive the death of any machine.** So it is written down before anything else happens. A
database, the **run store**, holds one row per run and one row per task. The servers that researchers talk
to are the **eval API**. The call is `start_run(checkpoint, suite, priority, key)`. The API inserts the
run row first and answers with the run id afterwards. The key is an id that the caller made up, and its
column is unique, so a call that is sent twice creates one run and not two. A key used like this is an
**idempotency key**. [Section 9]

Two decisions about the rows matter later:

- The id of a task row is built from the run id and the id of the task in the suite: `run_id/task_id`. An
  id that can be computed again and always comes out the same is called **deterministic**. 3.3 shows why
  this matters.
- The run row keeps no counter of finished tasks. Progress is counted from the task rows whenever someone
  asks. A separate counter could get out of step with the rows that it counts. The rows are the only
  truth. The run row does store how many tasks the suite has, so that 1,000 finished rows can never be
  mistaken for a complete run of 2,000.

**3.3 Something must take the run through its steps.** A run has four steps: create the task rows, get a
loaded model, wait for the tasks, and compute the score. The rows come first for a reason: 3.7 will show
that some tasks may already have a result, and if all of them do, the run needs no GPUs at all. The
program that does this for one run is called the **orchestrator**. There is one per run.

The orchestrator keeps nothing important in its own memory. Every step it finishes is visible in the run
store. If it dies, a new orchestrator reads the rows and continues at the step that comes next.

What if it dies in the middle of creating the task rows? The new orchestrator creates all of them again.
The row `run-88/task-0417` already exists, so the database refuses the second insert, and the orchestrator
moves on. Only the missing rows are really created. Doing the fan-out twice gives the same rows as doing
it once. An operation with that property is called **idempotent**, and here it follows from the
deterministic ids. [Section 8]

**3.4 The model must be loaded, and that takes 5 minutes.** Step 2 showed that loading per task is out of
the question. So loading is separated from the tasks. A pool of machines with GPUs keeps checkpoints
loaded and answers calls. These are the **model servers**. A checkpoint that is loaded on a group of GPUs
and ready to answer is called a **deployment**. A program called the **GPU scheduler** decides which GPUs
hold which checkpoint.

The orchestrator asks the GPU scheduler for a deployment of its checkpoint and waits about 5 minutes for
the loading. All tasks of the run then call that one deployment. If two runs use the same checkpoint, for
example on two suites, they share one deployment. The orchestrator holds the deployment with a **lease**,
which is a claim that expires unless it is renewed. So an orchestrator that died cannot hold GPUs forever.
[Section 5]

How can one loaded model serve many tasks at once? The model server collects the calls that arrive within
a few milliseconds and runs them through the model together. This is called **batching**, and it uses a
GPU far better than one call at a time.

**3.5 Many machines run the tasks, and two of them must not take the same one.** The machines that run
tasks are the **task workers**. A worker asks for a task and takes it with a write that only succeeds if
the task is still free: "set this task to RUNNING, raise its attempt number by 1, and give me a lease of
30 seconds, but only if its state is still PENDING". The database runs that as one indivisible step, so
only one worker can win. A write like this is a **conditional write**, and taking a task this way is a
**claim**. [Section 4]

While it works, the worker sends a short "still alive" message every 10 seconds, a **heartbeat**, which
renews the lease. If the worker dies, the heartbeats stop, the lease expires, and the task goes back to
PENDING for another worker.

At the end the worker writes the result with one more condition: "only if the attempt number is still
mine". Why: a worker can be paused for a minute, lose its lease without knowing, and wake up after another
worker took the task over. Its attempt number is then out of date, and its write changes nothing. A number
used like this is called a **fencing token**. [Section 7]

**3.6 What happens inside one task.** The worker starts a fresh sandbox, which is an isolated machine for
this one task. It gives the model the prompt. Then it repeats, about 30 times: call the model, carry out
in the sandbox what the model asked for, and send the result back to the model. At the end a **checker**
decides whether the task was solved. Two properties are important:

- **The checker runs outside the sandbox, on a clean copy of the tests.** The model acts inside the
  sandbox and can change every file there, including the tests. A checker inside the sandbox could be
  fooled, and the score would mean nothing.
- **A task starts from a fresh sandbox and changes nothing outside it.** So its result depends only on its
  inputs. A task like this is called **pure**. This is what makes a retry safe: the sandbox of a failed
  attempt is thrown away, the task runs again from the start, and nothing is left over from the first
  attempt.

**3.7 Do not compute the same thing twice.** Every task result is stored in a **result store**, under a
key that is computed from everything that determines the result:

```
key = hash(checkpoint id, suite version, task id, seed, harness version)
```

Three words in that line need a definition. A **hash** is a function that turns any data into a short
fingerprint of fixed length, and the same data always gives the same fingerprint. The **seed** is the
number that fixes the random choices of a run, so that the run can be repeated. The **harness** is the
code that runs a task: it builds the prompt, passes messages between the model and the sandbox, and calls
the checker. If the harness changes, results can change, so its version is part of the key.

Storing a result under a key that is computed from the content of the computation is called
**content-addressed**. Before a task is run, its key is looked up. If a result is there, the task is
marked DONE at once and nothing runs. This gives three things for free:

- The same checkpoint on the same suite version a second time: every result is found.
- A run that was interrupted and is started again: the finished tasks are found.
- Two runs that overlap in some tasks: the shared tasks are computed once.

**3.8 Two kinds of failure.** A task can end without a pass for two very different reasons:

- The model's answer was wrong. This is a **model failure**. It is a real result. It is recorded as a fail
  and is never retried, because retrying until a pass appears would make the score meaningless.
- Something around the model broke: the sandbox crashed, the model server went away, or the checker itself
  crashed. This is an **infrastructure failure**. It says nothing about the model. The task goes back to
  PENDING and runs again.

If infrastructure failures were recorded as fails, a bad day in the datacenter would look like a worse
model.

A task that keeps failing for infrastructure reasons must still stop at some point. So there is a limit on
attempts per task, for example 3. After that the task is set to FAILED-final with the reason. The final
score then says "1,997 of 2,000 tasks scored, 3 failed for infrastructure reasons". It does not count them
as wrong, and it does not silently leave them out. That is what "a score they can trust" means.

**3.9 Flaky tasks.** A task is **flaky** when it gives different results on runs that should be identical,
for example because the model makes random choices or because a test depends on timing. Then two runs of
the same checkpoint can score 69 and 71, and nobody can tell whether a new checkpoint at 71 is really
better. There are three measures:

- Fix the seed, so that the random choices are the same every time.
- Or run every task k times and report the average together with the spread of the results. The spread is
  called the **variance**.
- Mark tasks that are known to be flaky in the suite version, so that they can be reported separately.

**3.10 Urgent runs go first.** Every run has a priority class, for example "release" and "nightly". The
waiting tasks are kept in one queue per class, and workers take from the highest class first. That creates
a new problem: if urgent runs keep arriving, the nightly runs never get a turn. This is called
**starvation**. The fix is a guaranteed minimum for the low class, for example 10% of the worker slots,
which it keeps whatever else is waiting.

**3.11 Partial results and cancel.** Partial results need nothing new. The dashboard counts the task rows
of the run and shows, for example, "1,240 of 2,000 done, score so far 70%, 760 missing". To cancel, the
API sets the run row to CANCELLED. Every worker learns of it in the reply to its next heartbeat and stops
its task. The orchestrator gives the deployment back.

**The picture.** These are the parts from above.

```
researcher ─▶ EVAL API ─▶ RUN STORE (run, task rows) ◀─ ORCHESTRATOR (one workflow per run)
                                   ▲                         │ 1. fan out tasks
                             TASK WORKERS (pull)             │ 2. lease GPUs, load checkpoint
                              │        │                     │ 3. fan in, aggregate
                        SANDBOXES   MODEL SERVERS (loaded checkpoint, batched) ◀─ GPU SCHEDULER
                              └─▶ RESULT STORE (per task, content-addressed) ─▶ dashboard
```

In the picture, "workflow" means the sequence of steps that the orchestrator takes one run through, and
"aggregate" means computing the one score from the task results. "Pull" means that the workers ask for
tasks. Nobody pushes tasks to them.

**The calls of the API.** Each one comes from an answer in step 1.

| Call | Why it exists |
|---|---|
| `start_run(checkpoint, suite, priority, key) → run_id` | Starts a run. The priority is for 3.10, the key for 3.2 |
| `status(run_id)` | Researchers want partial results: tasks done, score so far, tasks missing |
| `cancel(run_id)` | A newer checkpoint often makes an older run pointless |

**The rows.** Each field was introduced by one of the problems above.

| Row | Field | Purpose |
|---|---|---|
| Run | `id`, `key` | The name of the run, and the idempotency key of `start_run` |
| Run | `checkpoint`, `suite`, `suite_version`, `task_count` | What is evaluated, and how many tasks a complete run has (3.2) |
| Run | `priority` | The class of the run (3.10) |
| Run | `state`, `deployment` | Where the orchestrator is in its four steps, and which loaded model the tasks call |
| Run | `final_score` | Written once, at fan-in, together with the number of tasks it is based on |
| Task | `id` | `run_id/task_id`, deterministic (3.2) |
| Task | `state` | PENDING, RUNNING, DONE or FAILED-final |
| Task | `attempt`, `owner`, `lease_until` | For the claim, the lease and the fencing token (3.5) |
| Task | `result_key` | The key of 3.7, which points into the result store |
| Task | `failure_reason` | Filled for FAILED-final (3.8) |

## One request end to end

Trace one run through every part. Interviewers ask for this, and it is the fastest way to find a hole in
your own design.

1. **Start.** A researcher calls `start_run(checkpoint, suite, priority, key)`. The API inserts 1 run row.
   The orchestrator creates 2,000 task rows. For each task it looks up the key in the result store, and a
   task whose result is already there is marked DONE at once.
2. **Get a model.** The orchestrator asks the GPU scheduler for a deployment of this checkpoint. If
   another run already uses the same checkpoint, it shares that deployment. If not, it waits about 5
   minutes for the loading.
3. **Run the tasks.** The tasks can now be claimed. Workers take them in the order of priority. Each
   worker runs its task as in 3.6 and writes the result to the result store and to the task row.
4. **Watch.** The dashboard counts the task rows: 1,240 of 2,000 done, the score so far, and the number
   that is still missing.
5. **Finish.** When every task is DONE or FAILED-final, the orchestrator computes the final score, writes
   it with the number of tasks it is based on, and gives the deployment back.

## Failure drill

Go through the parts one by one and let each of them fail. For each failure say three things: what is
observed, what the system does, and why the result is still correct.

**Training takes the GPUs away in the middle of a run.** Taking a resource away from a user that has lower
priority, without asking, is called **preempting** it. The model servers of the run's deployment
disappear, and every model call of the tasks in progress fails. The workers report an infrastructure
failure. Those tasks go back to PENDING, and this does not count as one of their attempts. The reason:
nothing was wrong with the tasks, and preemption can happen several times a day, which would otherwise use
up the limit of 3. Their sandboxes are thrown away. The finished tasks are not touched: their results are
in the result store. The orchestrator marks the run as waiting for a model, so that no task is handed out
in the meantime, and asks for a new deployment. When it is loaded, the run continues. What is lost is the
partial work of the tasks that were in progress.

**A task worker dies.** Its heartbeats stop, the lease expires, and the task goes back to PENDING. Another
worker claims it as the next attempt, with a fresh sandbox. The old sandbox is thrown away. This is safe
because tasks are pure.

**The checker crashes.** A checker that crashed has said nothing about the model's answer. So this is an
infrastructure failure, and the task is retried. It is different when the checker runs properly and says
"wrong": that is a model failure, a real result, and it is never retried.

**A task is flaky.** This is 3.9. Run every task k times or with fixed seeds, report the variance, and
mark the tasks that are known to be flaky in the suite version.

**The orchestrator dies between fan-out and fan-in.** Nothing is lost, because the state of the run is in
the rows. A new orchestrator reads the run row and the task rows and continues. If it repeats the fan-out,
the deterministic ids make that harmless (3.3).

**Three tasks never finish.** Each of them reaches the limit on attempts and is set to FAILED-final with a
reason. So the fan-in does not wait forever. The final score says "1,997 of 2,000" and names the three. It
does not hide them.

**A newer checkpoint arrives, and the old run is pointless.** The old run is cancelled. Its run row is set
to CANCELLED, the workers learn of it at their next heartbeat and stop, and the deployment is given back,
so the GPUs are free for the new run. The results of its finished tasks stay in the result store.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [15] Loading the model takes five minutes. Do you do that for every task?
- [21] Training takes your GPUs away in the middle of a run. What happens to the 600 tasks in flight?
- [26] The score says 71 percent. Yesterday's run of the same checkpoint said 69. Why, and what do you do?
- [32] A nightly sweep of 40 runs is in the queue and a release evaluation arrives. Walk me through it.
- [37] The orchestrator process dies right after it created half of the task rows.

## Answers to the curveballs

**"Loading the model takes five minutes. Do you do that for every task?"** No. A run of 2,000 tasks would
spend 10,000 minutes on loading, which is about 167 hours, and for many tasks the loading would take
longer than the task. The checkpoint is loaded once, as a deployment on the model servers, and every task
of the run calls it. Several runs of the same checkpoint share one deployment. One loaded model serves
many tasks at once because the server batches the calls. (See 3.4.)

**"Training takes your GPUs away in the middle of a run. What happens to the 600 tasks in flight?"** Their
model calls fail. That is an infrastructure failure, so the 600 tasks go back to PENDING, and this does
not count as one of their attempts. Their sandboxes are thrown away, so the partial work of those 600 is
lost. Every task that was already finished keeps its result, because the results are in the result store.
The orchestrator marks the run as waiting, gets a new deployment when GPUs are free again, waits 5 minutes
for the loading, and the 600 tasks run again from the start. (See the first case of the failure drill.)

**"The score says 71 percent. Yesterday's run of the same checkpoint said 69. Why, and what do you do?"**
First find out what was different between the two runs. If the checkpoint, the suite version, the seed and
the harness version had all been the same, every result would have come out of the result store, and the
two scores would be identical. So one of them differs, or the number of scored tasks differs. The usual
causes are different seeds, flaky tasks, a new harness version, or tasks that ended as FAILED-final in
only one of the runs. Two points on 2,000 tasks are 40 tasks, so list the tasks whose result changed, in
both directions. What to do: fix the seeds, or run every task k times and report the average with its
variance, mark the flaky tasks, and always show next to the score how many tasks it is based on. Only then
can anyone say whether 2 points are a real difference. (See 3.8 and 3.9.)

**"A nightly sweep of 40 runs is in the queue and a release evaluation arrives. Walk me through it."** The
release run is started with the higher priority class. Its rows are created, and the tasks that already
have a result are marked DONE. Then it needs a loaded model. If the evaluation GPUs are all held by
nightly deployments, the GPU scheduler takes one of them away for the release run. For that nightly run
this is the same as a preemption by training: its tasks in progress go back to PENDING and its finished
tasks are kept. Worker slots that become free go to the release tasks first. The nightly runs keep their
guaranteed minimum, for example 10% of the slots, so they move slowly and do not stop. When the release
run is finished, its deployment is given back and the sweep gets everything again. Nothing that was
finished is computed a second time. (See 3.10.)

**"The orchestrator process dies right after it created half of the task rows."** The run row exists, and
it says that the tasks are still being created. A new orchestrator takes the run over and starts the
fan-out again from the first task. For the 1,000 rows that exist, the insert is refused, because the id
`run_id/task_id` is already there. The 1,000 that are missing are created. Only after that does it mark
the fan-out as complete. The run row also stores that the suite has 2,000 tasks, so the fan-in can never
take the first 1,000 rows for the whole run. (See 3.2 and 3.3.)

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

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
