# Distributed job execution

Read this page from top to bottom. Each section starts from something that breaks in the design so far,
and adds one part to fix it. Section 17 lists what to redraw from memory.

## 1. What the round asks

The interviewer gives a vague request, something like "run long jobs reliably on many machines". A
**job** here is a piece of work that takes minutes to hours: a script, a training run, an evaluation.

Your first task is not to draw. It is to ask questions, reduce the request to two or three requirements,
and say them aloud. For this kind of system they are almost always these:

1. A job that was accepted is never lost. It always reaches a final state: succeeded, failed or cancelled.
2. A machine that dies does not lose much work, and a job that happens to run twice still leaves one
   correct result.
3. The person who submitted a job can see its status at any time.

The rest of this page builds a design that meets these three, one problem at a time.

## 2. The starting point, and why it fails

The simplest system: a client sends a job to one server. That server runs the job and replies when it is
done. Three things break:

- The server dies during the job. The job is gone, and nothing remembers that it existed.
- A job takes two hours, so the client would have to hold a connection open for two hours.
- One server can run only so many jobs at once.

So we need three things: a lasting record of every job, a way to answer the client at once, and many
machines that do the work.

## 3. The basic parts

- **API.** The servers that clients talk to. They run no jobs themselves. They are *stateless*: they keep
  nothing in memory between two requests. So any copy can answer any request, and losing one copy loses
  nothing.
- **Job store.** A database with one row per job. It is the single source of truth: if the row says
  RUNNING, the job counts as running, whatever any machine believes. The API writes the row *before* it
  answers the client. That is what makes requirement 1 true.
- **Workers.** The machines that run jobs. There are many, and any of them may die at any time.
- **Object store.** Storage for large files (outputs, logs, saved progress), found by a path. The rows in
  the database stay small and hold paths into the object store.

One term: the parts that decide and record (the API, the job store, and a scheduler that comes later) are
together called the **control plane**. The workers are where the work itself happens.

The flow so far:

1. The client submits a job. The API inserts a row with state PENDING and returns a job id at once.
2. A worker takes a PENDING job and runs it.
3. The worker writes the output to the object store and sets the row to SUCCEEDED.
4. The client asks the API for the status.

Each of the next sections is one way in which this flow breaks.

## 4. Problem: two workers take the same job

Two workers look for a PENDING job at the same moment. Both see job 7, and both start it. This is the
lost update from `01-transactions.md`: two parties read the same value and both act on it.

The fix: taking a job must be a single step that only one worker can win. The tool for that is a
**conditional write**, which is a write that only happens if a condition on the current row still holds.

```
update jobs
set    state = 'RUNNING', owner = 'worker-3'
where  id = 7 and state = 'PENDING'
```

The database runs this as one indivisible step. For the first worker the condition holds, so the row
changes, and the database reports "1 row changed". For the second worker the state is already RUNNING,
so the condition fails, and the database reports "0 rows changed". The second worker knows it lost and
looks for another job.

Taking a job in this way is called a **claim**. Another name for a conditional write is *compare-and-set*.
Use the same pattern for every change of state in this design.

## 5. Problem: a worker dies while it runs a job

The row says "RUNNING, owner worker-3", and it will say that forever. Nobody is working on the job. The
control plane cannot tell a dead worker from a busy one.

The fix has three parts:

- A **lease** is a claim that expires. When a worker claims a job, the row also gets
  `lease_until = now + 30 s`. It means "this worker owns the job until that time".
- A **heartbeat** is a small message that the worker sends every 10 seconds while it works. Each
  heartbeat moves `lease_until` to 30 seconds from now. So the lease of a living worker never runs out.
- The **reaper** is a background process in the control plane. It looks regularly for rows that are
  RUNNING and have `lease_until` in the past. Such a worker has stopped sending heartbeats, so it is
  treated as dead. The reaper sets the job back to PENDING, and another worker can claim it.

Why 30 and 10? The lease lasts three heartbeats, so one lost heartbeat does not raise a false alarm. A
shorter lease means faster recovery but more false alarms.

The reply to a heartbeat is also a channel back to the worker. It can say "the user asked to cancel" or
"you no longer own this job, stop".

## 6. The job row and its states

Now the row and its states can be written down. Some fields belong to later sections.

| Field | What it is for |
|---|---|
| `id` | The name of the job |
| `idempotency_key` | Recognizes a submit that was sent twice (section 9) |
| `spec` | What to run |
| `state` | PENDING, RUNNING, SUCCEEDED, FAILED or CANCELLED |
| `attempt` | How many times the job has been handed out (section 7) |
| `owner` | The worker that holds the job now |
| `lease_until` | When that ownership ends unless a heartbeat extends it |
| `run_after` | The earliest time the job may be claimed. Used to delay a retry (section 13) |
| `checkpoint_ref` | Path to the saved progress (section 8) |
| `result_ref` | Path to the output |
| `cancel_requested` | Set when the user asks to cancel |

```
PENDING ──claim──▶ RUNNING ──finished────────────────▶ SUCCEEDED
   ▲                 │ ├──failed, attempts left──────▶ PENDING (after a wait)
   │                 │ ├──failed, no attempts left───▶ FAILED
   └──lease expired──┘ └──cancel requested───────────▶ CANCELLED
```

Every arrow is one conditional write that names the state it expects to find.

## 7. Problem: the worker was not dead, it only stopped for a while

A worker can freeze for a minute and then continue as if nothing happened. Three common causes: the
language runtime pauses the program to clean up memory (a *garbage collection pause*), the machine is
overloaded, or the network between the worker and the control plane is cut for a while (a *network
partition*). The worker does not notice that time has passed.

```
0:00   worker A claims job 7. Its lease runs until 0:30
0:05   worker A freezes
0:30   the lease expires. The reaper sets job 7 back to PENDING
0:40   worker B claims job 7
1:30   worker A wakes up, finishes, and writes "job 7 SUCCEEDED, here is the result"
```

Now A's result is recorded while B is still working, and B will write a second result later.

The lesson: **a lease tells everyone who should be working. It cannot stop the old worker from writing**,
because the old worker does not know that its lease is over.

The fix is a number that goes up every time the job is handed out. In this design that number is the
`attempt` field. A claim sets `attempt = attempt + 1`, and the worker remembers the value it got. Every
later write of that worker carries the number in its condition:

```
update jobs
set    state = 'SUCCEEDED', result_ref = ...
where  id = 7 and attempt = 1
```

At 1:30 the row has `attempt = 2`, because B claimed the job. So A's write changes 0 rows. A sees that
and stops. A number used in this way is called a **fencing token**: it fences off writers that are out
of date. It is the same idea as the version check in `01-transactions.md`, section 8.

Two details:

- Lease times are measured with the clock of the control plane (the database), never with a worker's
  clock. Clocks on different machines disagree.
- A worker that cannot reach the control plane for longer than its lease should stop the job by itself.
  It has to assume that the job was given to someone else.

## 8. Problem: the worker finished the job and died before it said so

Interviewers nearly always ask this one.

**What happens.** The work is done and the output may be written. But the row still says RUNNING. The
lease expires, the reaper sets the job to PENDING, and another worker runs the whole job again.

**Can the second run be prevented?** No. The control plane cannot tell "died just before finishing" from
"died just after finishing, before reporting". The only safe choice is to run the job again. So any job
may run more than once. This is called **at-least-once execution**. Execution that happens exactly once
cannot be built.

**What can be built** is a job for which running twice has the same effect as running once. An operation
with that property is called **idempotent**. The sentence to say in the round: "Execution is at least
once. I make the effects idempotent, and together that gives the effect of exactly once."

A job has three kinds of effect, and each has its own fix:

- **Output files.** Every attempt writes into its own folder, `out/{job_id}/attempt-{n}/`, so two attempts
  never write into the same file. Then one final step makes one of them the official result: a
  conditional write of `result_ref` with `where attempt = n`. Only one attempt can win that step. An
  attempt that finds a result already recorded stops and does not write a second one.
- **Calls to other services**, for example sending a message or writing to another system. With each
  call the job sends an id that is built from the job id and the step, for example `job-7/step-3`. The id
  is the same in every attempt. The other service remembers the ids it has handled and ignores a repeat.
  Such an id is called an **idempotency key**. It must not contain the attempt number, or the second
  attempt would look like a new request.
- **Marking the job done.** This is the conditional write with the attempt number from section 7.

**Long jobs need checkpoints.** A job of six hours that dies in hour five should not start again from
zero. So the job saves its progress to the object store every few minutes. Such a save is a
**checkpoint**, and the row keeps its path in `checkpoint_ref`. The next attempt starts from the last
checkpoint. The job then loses minutes and not hours, which is requirement 2.

## 9. The client's side

**Submitting.** The API answers at once with a job id. In HTTP the status code for this is 202, which
means "accepted, not finished yet". Never keep a request open for hours.

**Problem: the answer to a submit gets lost.** The client sent the submit, and the network dropped the
reply. The client does not know whether the job exists, so it sends the submit again, and now there are
two jobs. The fix is the idea from section 8 in the other direction. The client makes up an id for the
request and sends it along. This is again an *idempotency key*. The job store has a unique constraint on
that column. A second submit with the same key inserts nothing, and the API returns the id of the job
that already exists.

**Learning the result.** There are four ways, from simple to elaborate:

- **Polling.** The client asks "what is the status of job 7?" every few seconds. It is simple, but most
  answers are "still running", so it wastes requests.
- **Long-poll.** The client asks, and the API holds the question open until something changes or about 30
  seconds pass. Then it answers, and the client asks again. News arrives almost at once, with few
  requests. This is a good default.
- **Stream.** One connection stays open and the server sends events as they happen. Use it for live logs.
- **Webhook.** The client gives a URL, and the system calls it when the job ends. The system then has to
  retry that call when the client's server is down.

**Logs.** Store the log of a job as a stream that is only ever appended to. Every chunk has an *offset*,
which is its position in the stream. A client that reconnects says "send me everything from offset
8,410". Nothing is lost and nothing is shown twice.

## 10. The whole picture

Be able to draw this in three minutes. Every part was introduced above.

```
 client ──submit(job, idempotency_key)──▶ API (stateless, several copies)
    ▲                                        │ insert row PENDING
    │ status: poll / long-poll / stream      ▼
    │                                   JOB STORE (the source of truth)
    │                                        ▲            ▲
    │                    claim, heartbeat,   │            │ expired leases, retries
    │                    complete            │         REAPER / SCHEDULER
    │                                   WORKERS
    │                                        │
    └──── logs, results ◀── OBJECT STORE ◀───┘  (checkpoints, logs, output)
```

One job from start to end:

1. The client submits with key K. The API inserts the row as PENDING and returns the job id.
2. A worker claims the job with a conditional write. The row becomes RUNNING with attempt 1 and a lease.
3. The worker runs the job. Its heartbeat extends the lease every 10 seconds.
4. The job saves checkpoints to the object store, and the row gets their path.
5. The job ends. The worker writes the output into the folder of attempt 1, and then sets SUCCEEDED and
   `result_ref` with `where attempt = 1`.
6. The client, which was long-polling, sees SUCCEEDED and reads the output.

## 11. How a job reaches a worker: pull or push

There are two ways:

- **Pull.** A worker asks the control plane "do you have a job for me?" and claims what it gets.
- **Push.** A scheduler in the control plane chooses a worker for each job and sends the job there.

| Question | Pull | Push |
|---|---|---|
| What happens when workers are full? | A full worker simply does not ask. | The scheduler must know the free capacity of every worker. |
| Who must be able to reach whom? | Workers only make outgoing calls. | The control plane must be able to reach every worker. |
| How fast does a job start? | After the next ask. With long-poll that is almost at once. | At once. |
| Can you choose the machine? | Hardly. A worker takes what is next. | Yes: the right GPU type, the machine that has the data, tight packing. |
| What happens when a worker dies? | It stops asking. | The scheduler must notice and move its jobs. |

The first row has a name. **Backpressure** is any way in which a busy part slows down the parts that
feed it. With pull you get it without extra work.

The default answer is **pull with long-poll**. Move to push when it matters which machine gets a job, for
example with GPUs.

## 12. Do you need a queue?

Many people draw a queue between the API and the workers straight away. A **queue**, or *message broker*,
is a separate system that holds messages until a consumer takes them. Expect the question "why do you
need that?".

**Start without one.** The database is the queue: workers claim rows as in section 4. That is one system
with one truth, and it is good for thousands of claims per second. If you are asked how many workers can
pick rows without blocking each other: the statement `select ... for update skip locked` lets each worker
take a different PENDING row and skip the rows that another worker is taking.

**When to add one.** When the rate is much higher than that, or when many different consumers need the
same events.

**What goes wrong when you add one.** Two systems now hold information about the same job, and they can
disagree. A message says "job 7 is ready" while the row says that job 7 was cancelled. Or the same message
is delivered twice.

**The rule that keeps it safe.** The database holds the truth. A message is only a hint: "job 7 may be
ready". A worker that receives the hint still does the conditional claim on the database. A duplicate or
outdated message is then harmless, because its claim fails.

Two related terms:

- **Visibility timeout.** When a consumer takes a message, a broker hides it for a fixed time, and shows
  it again if the consumer did not confirm it. That is a lease, made for tasks of a few seconds. For jobs
  of hours the worker would have to extend it again and again, which is the lease and heartbeat that we
  already built.
- **Outbox pattern.** The problem: the API has to insert the job row *and* publish a message. If it
  crashes between the two, one exists without the other. The fix: in one database transaction, insert
  the job row and also a row in a second table, the *outbox*. A small separate process reads the outbox
  and publishes the messages. A message may be published twice, and that is harmless for the reason
  above.

## 13. Retries

When a job fails, the first question is whether another try can help.

- A **transient** failure may go away by itself: a timeout, "too many requests" (HTTP status 429), a
  service that is briefly unavailable (503), or a worker that died. Retry these.
- A **permanent** failure will happen again every time: bad input, or an error raised by the job's own
  code. Fail the job at once and do not waste attempts.

How to retry:

- Wait before each retry, and wait longer each time: 1 second, then 2, then 4. This is **exponential
  backoff**. The `run_after` field holds the time before which the job may not be claimed.
- Add a random amount to every wait. This is **jitter**. Without it, all the jobs that failed together
  retry together and cause the same overload again.
- Stop after a maximum number of attempts, for example 3. The job then goes to FAILED, where a person can
  look at it and run it again. This final resting place is often called a *dead letter* state.

Three cases worth mentioning:

- A **poison job** crashes every worker that runs it, for example by using all the memory. If attempts
  were counted only when a worker reports a failure, this job would never be counted, because the worker
  dies before it can report. So count the attempt at the claim. Section 7 already does that.
- **Separate budgets.** "The worker died" is not the job's fault. "The job's code failed" is. Count the
  two separately, so that unlucky jobs are not marked FAILED.
- **Timeouts at three levels.** Per heartbeat: is the worker alive? Per step: is the job making progress?
  Per job: has it run too long in total?

## 14. Inside one worker: threads

The round mentions multithreading. This is where it comes in.

- **Slots.** A worker runs several jobs at once. Run each job in its own *process*, not as a thread
  inside the worker's process. A job that crashes or leaks memory then kills only itself.
- **Two threads per job.** A *work thread* runs or supervises the job. A *heartbeat thread* sends the
  heartbeat every 10 seconds. They must be separate. Otherwise a job that is busy for a minute would miss
  its heartbeats and lose its lease.
- **The danger of separating them.** The work thread hangs forever, stuck on a lock or in an endless
  loop, while the heartbeat thread keeps saying "alive". The lease never expires and the job never ends.
  The fix: the heartbeat carries a **progress counter** that the work thread increases as it advances.
  If the counter stands still for longer than the step timeout, the control plane treats the job as
  stuck.
- **Shared data between the two threads.** The cancel flag, the "lease lost" flag and the progress
  counter are written by one thread and read by the other. Protect them with a lock, or use atomic
  values.
- **A full worker stops asking for jobs.** This is the backpressure from section 11.
- **Graceful drain.** When a worker is told to shut down, for example during a deploy, the operating
  system sends it a signal named SIGTERM. The worker then stops asking for jobs, lets its running jobs
  save a checkpoint, gives back its leases at once so that the jobs do not wait 30 seconds for the
  expiry, and exits.
- **Cancel.** The user sets the flag in the row. The worker learns of it in the next heartbeat reply. It
  first asks the job to stop. If the job has not stopped after a grace period, the worker kills the
  process.

## 15. What breaks first when the load grows

The interviewer will ask "what breaks first at 100 times the load?". Go in this order.

1. **The job store, because of heartbeats.** Every running job causes a write every 10 seconds. With
   1,400 jobs running that is 140 writes per second, which one database handles. At 100 times the load
   it is 14,000 per second, which one database node does not. Fixes: a longer heartbeat interval. Keep
   heartbeats in memory and write to the database only now and then. Split the data over several
   databases by customer or by job id, which is called *partitioning*.
2. **The reaper and scheduler.** One process that scans all jobs becomes too slow. Either split the jobs
   among several such processes, or keep one active with a standby. The standby takes over through a
   lease of its own, a *leader lease*, and its writes need a fencing token too, for the reason in
   section 7.
3. **One customer floods the system.** A customer is often called a *tenant*. One tenant submits 50,000
   jobs, and all the others wait. Fixes: a limit on running jobs per tenant, and taking jobs from the
   tenants in turn.
4. **Not enough workers.** Add workers automatically. The signal is the age of the oldest PENDING job,
   not the CPU load. CPU load says how busy the workers are. The age of the queue says whether users
   are waiting.
5. **Everything retries at once after an outage.** This is called a *thundering herd*. Fixes: jitter, and
   a limit on how fast jobs are let back in.

## 16. Build it or buy it: durable execution

Everything above is the "build it yourself" design. There is also something you can buy or adopt: a
**durable execution engine**, also called a workflow engine.

**What it is.** You write the job as ordinary code: a sequence of steps. The engine records the result of
every step when it completes. If the machine dies, the engine starts the same code on another machine,
feeds it the recorded results up to the point it had reached, and lets it continue from there. The
leases, retries and timeouts of this page are inside the engine.

**Why it is worth mentioning.** A public engineering write-up from a team that runs coding agents for
hours tells this story. Their first design had workers that picked up a task and looped on it until it
was done. It was fragile, about 90% reliable. They were about to build retries, scheduling across
machines and durability themselves. They moved to a durable execution engine, and reliability went
above 99%.

Three more lessons from the same write-up:

- **Many short workflows, not one that lives forever.** Each workflow ends after one task. That makes it
  much easier to deploy new code while work is running.
- **Every step is its own *activity* with its own timeout and retry policy.** A model call and a test run
  of 30 minutes need different limits.
- **Three kinds of state are kept apart**: the loop itself (inside the engine), the machine it works on
  (a virtual machine that can be paused, resumed or replaced), and the conversation with the user (a
  store that is only appended to, and that streams to clients).

In the round: design the build version, because it shows that you understand the problems. Then say that
you would look at buying, and why.

## 17. Redraw from memory

Three things: the picture in section 10, the state diagram in section 6, and this table.

| What dies | What you see | How it recovers |
|---|---|---|
| A worker | Its jobs stop | The lease expires, the reaper sets the job to PENDING, and a new attempt starts from the checkpoint |
| A worker is slow, not dead | Two attempts run at once | The fencing token rejects the writes of the old attempt |
| An API server | Requests in progress fail | The client retries with the same idempotency key |
| The reaper or scheduler | No lease expiry and no retries. Running jobs continue | A standby takes the leader lease and scans the store |
| The job store | No state can change, and no job can be handed to another worker | A replica of the database takes over within seconds. Workers keep running and send their heartbeats and reports again |
| The network between a worker and the control plane | The worker cannot send heartbeats | The worker stops the job by itself once it could not extend the lease in time |
| A whole region | All of the above | The jobs are in the store. Start workers elsewhere and continue from the checkpoints |

Sentences to have ready:

- "A lease tells us who should be working. The attempt number stops everyone else from writing."
  (Section 7)
- "Execution is at least once. I make the effects idempotent, so the result is as if it ran once."
  (Section 8)
- "The database holds the truth. If I add a queue, a message is only a hint." (Section 12)
- "The first thing to break at higher load is the heartbeat writes on the job store." (Section 15)
