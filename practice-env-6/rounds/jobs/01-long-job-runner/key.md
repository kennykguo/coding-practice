# Key: Long job runner

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, written in the order of the 45 minutes. Every design decision comes after the
problem that forces it, so you can follow the reasoning without knowing the answer in advance.
`notes/02-job-execution.md` builds the same ideas more slowly. The section numbers in brackets point there.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- scale, how many, volume, per day | About 100,000 jobs a day. Mean 20 minutes, some run 6 hours.
- user, who, client, tenant, team | About 50 internal teams. Some submit 10,000 jobs at once.
- twice, duplicate, exactly once, idempot, side effect | Jobs write output files and some call other services. Running one twice must not corrupt anything.
- result, output, status, notify, know when | The submitter wants status at any time, logs while it runs, and the output at the end.
- gpu, hardware, resource, machine type | CPU machines only for now. All the same size.
- priority, deadline, order, fair | No strict order. One team must not block the others.
- checkpoint, resume, restart, progress | Good question. Jobs can save progress if you give them a way to.
- cancel, stop, kill | Yes, users must be able to cancel.
- latency, start, how fast, wait | Start within a minute when there is capacity.
- depend, dag, workflow, chain | Single jobs only. No dependencies between jobs.
- loss, lose, durab | An accepted job must never be lost.

## Step 1 (minutes 0 to 5): from the answers to the requirements

The prompt says only this: scripts that take minutes to hours must run on many machines, and work must not
be lost when a machine goes away. That is not enough to design anything, so the first task is to ask.

Every answer in the list above changes the design. This table shows how:

| What you learn | What the design therefore needs |
|---|---|
| An accepted job must never be lost | A lasting record of every job, written before the client gets its answer |
| A job can run 6 hours, and machines go away | A way to notice a dead machine and give its job to another one. Also saved progress, so that 5 hours of work are not repeated |
| Running a job twice must not corrupt anything | Output files and calls to other services built so that a second run changes nothing |
| The submitter wants status, logs and the output | A job state that can be read at any time, and logs that are stored while the job runs |
| 50 teams, and one of them may send 10,000 jobs at once | A rule for whose job is next, so that one team cannot fill all the machines |
| Users can cancel | A way to tell a running job to stop |
| A job should start within a minute | Machines must learn of a new job within seconds |
| Only CPU machines of one size, no order, no jobs that depend on other jobs | Nothing. These answers make the problem smaller |

Now reduce the table to three requirements and say them aloud:

1. An accepted job is never lost, and it always reaches a final state: succeeded, failed or cancelled.
2. A machine that dies loses at most a few minutes of work, and a job that happens to run twice still
   leaves one correct result.
3. Status and logs are available at any time, and one team cannot block the others.

Then say what you leave out: jobs that depend on other jobs, GPUs, a strict order of execution, and
running code that you do not trust. These are called **non-goals**. Saying them takes ten seconds, and it
shows that you chose the scope on purpose.

## Step 2 (minutes 5 to 10): three numbers

**Why calculate anything?** To find out which part of the system will be under load. The method is in
`notes/04-numbers.md`, section 5.

**How many jobs arrive per second?** A day has 86,400 seconds. 100,000 jobs ÷ 86,400 seconds ≈ 1.2 jobs
per second. On top of that there can be a burst of 10,000 jobs in a single call.

**How many jobs run at the same time?** Use the rule "number in progress = arrival rate × duration". The
average job runs 20 minutes, which is 1,200 seconds. 1.2 per second × 1,200 seconds ≈ 1,400 jobs.

**How many machines?** Suppose one machine can run 4 jobs at once. 1,400 ÷ 4 = 350 machines. Add 30% so
that a busy hour or a few dead machines do not cause a queue: about 450 machines.

**How many database writes per second?** Step 3 will show that every running job reports "still alive"
every 10 seconds, and that each report is one write. 1,400 jobs ÷ 10 seconds = 140 writes per second. One
database machine handles a few thousand writes per second, so one database is enough.

**What the numbers tell you.** The system is small. One ordinary database can hold all the job state.
So do not draw a queue system or several databases now. If the load were 100 times higher, the 140 writes
per second would be 14,000, and that is the first thing that would break. Say this now. The interviewer
will come back to it.

## Step 3 (minutes 10 to 20): the design, one problem at a time

Start from the simplest thing that could work: one server receives a job and runs it. Then go through the
requirements. Each time one of them fails, add one part.

**3.1 The job must survive the death of any machine.** So the job is written down before anything else
happens. A database holds one row per job. This database is the **job store**. Its row is the truth about
the job: if the row says RUNNING, the job counts as running, whatever any machine believes. The servers
that clients talk to are the **API**. The API inserts the row first and answers the client afterwards. If
the API dies before the insert, the client got no answer and sends the request again. If it dies after the
insert, the job is already safe. This gives requirement 1.

**3.2 A job takes hours, so the client cannot wait for the answer.** The API answers at once with a job
id. Later the client asks for the status with that id.

**3.3 One machine is not enough.** The jobs run on many machines, called **workers**. The next question is
how a job gets to a worker. There are two ways. In **pull**, each worker asks the API "do you have a job
for me?". In **push**, a central scheduler picks a worker and sends the job to it. Choose pull here, for
three reasons:

- A worker that is full simply does not ask. Nobody has to track how much room each worker has.
- A worker that died stops asking. Nobody has to notice that in order to stop sending it jobs.
- Push pays off when the choice of machine matters, for example with GPUs. Here all machines are the
  same.

To meet "start within a minute", the worker does not ask once a minute. It asks, and the API holds the
question open until a job appears or about 30 seconds pass. This is called a **long-poll**. A new job then
reaches a waiting worker almost at once. [Section 11]

**3.4 Two workers must not get the same job.** Two workers ask at the same moment, and both could be given
job 7. So taking a job is done with a write that only succeeds when the row is still unclaimed:

```
update jobs set state = 'RUNNING', owner = 'w7', attempt = attempt + 1, lease_until = now + 30 s
where  id = 7 and state = 'PENDING'
```

The database runs this as one indivisible step. For the first worker the condition holds and one row
changes. For the second worker the state is already RUNNING, so no row changes, and it is given a
different job. A write with such a condition is a **conditional write**, and taking a job in this way is a
**claim**. [Section 4]

**3.5 A worker can die in the middle of a job.** The row would say RUNNING forever, and nobody would be
working on the job. So a claim is only valid for a limited time. The row gets a field `lease_until`, set
to 30 seconds from now. A claim that expires like this is a **lease**. While the worker is alive, it
sends a short message every 10 seconds, a **heartbeat**, and each heartbeat moves `lease_until` forward
again. A background process, the **reaper**, looks for rows that are RUNNING with `lease_until` in the
past. It sets them back to PENDING, and another worker can claim them. [Section 5]

**3.6 A worker can also be paused and then continue.** A worker freezes for two minutes, for example
because its machine is overloaded. Its lease expires, and another worker claims the job. Then the first
worker wakes up. It does not know that time has passed, and it writes its result. Now two workers write
for one job. The lease cannot prevent this, because the paused worker never looks at the lease.

The fix is in the claim of 3.4: every claim raises the field `attempt` by 1, and the worker remembers the
number it got. Every later write by that worker has `and attempt = <my number>` in its condition. The
worker that was paused holds attempt 1, and the row now says attempt 2. So its write changes no row. The
worker sees that and stops. A number used like this is called a **fencing token**. [Section 7]

**3.7 Outputs, logs and saved progress are large.** They do not belong in database rows. They go into an
**object store**, which is storage for large files that are found by a path. The row holds only the
paths.

**3.8 A job of 6 hours must not start again from zero.** The answers said that jobs can save progress if
they are given a way. So the worker offers the job a call `save_checkpoint(bytes)`. The worker writes the
bytes to the object store and puts the path into the row. A saved state like this is a **checkpoint**.
After a failure, the next attempt gets the last checkpoint and continues from there. This gives the first
half of requirement 2.

**3.9 One team must not block the others.** If workers always took the oldest PENDING job, a team that
sends 10,000 jobs at 9:00 would occupy every machine for hours. So the API chooses the next job
differently. It goes through the teams that have PENDING jobs in turn and takes one job from each. This
is called **round-robin**. It also keeps a limit on how many jobs one team may have running at the same
time. This gives the second half of requirement 3.

**3.10 No queue.** Many people draw a message queue between the API and the workers. It is not needed
here: 1.2 jobs per second is far below what the database can serve directly. And a queue would be a
second place that holds information about jobs, which can then disagree with the database. Say: "The
database is the queue. I would add a separate queue only at a much higher rate, and then only as a hint,
with the claim still done on the database." [Section 12]

**The picture.** These are the five parts from above.

```
client ─▶ API ─▶ JOB STORE (database) ◀─ REAPER
  ▲                  ▲  claim, heartbeat, complete
  │                  │
  └─ status, logs  WORKERS (long-poll) ─▶ OBJECT STORE (output, checkpoints, logs)
```

**The calls of the API.** There are four, and each one comes from an answer in step 1.

| Call | Why it exists |
|---|---|
| `submit(spec, idempotency_key) → job_id` | Starts a job. The key is explained in step 4 |
| `status(job_id)` | The submitter wants the status at any time |
| `logs(job_id, from_offset)` | The submitter wants logs while the job runs. `from_offset` is the position up to which the client already has the log |
| `cancel(job_id)` | Users must be able to cancel |

**The job row.** Each field was introduced by one of the problems above.

| Field | Purpose |
|---|---|
| `id` | The name of the job |
| `key` | The idempotency key of the submit (step 4) |
| `tenant` | The team that owns the job, for the fairness rule in 3.9. "Tenant" is the usual word for one customer or team of a shared system |
| `spec` | What to run |
| `state` | PENDING, RUNNING, SUCCEEDED, FAILED or CANCELLED |
| `attempt` | How many times the job was claimed (3.6) |
| `owner`, `lease_until` | Who holds the job, and until when (3.5) |
| `run_after` | The earliest time of the next try, so that a failed job waits before it is retried |
| `checkpoint_ref`, `result_ref` | Paths into the object store (3.7, 3.8) |
| `cancel_requested` | Set by `cancel` |

**The states.** A job starts as PENDING. A claim makes it RUNNING. From RUNNING it goes to SUCCEEDED,
FAILED or CANCELLED. It goes back to PENDING when its lease expires, or when it failed and has tries left.
Draw this as a small diagram, and write "attempt + 1" on the claim arrow.

## One request end to end

Trace one job through every part. Interviewers ask for this, and it is the fastest way to find a hole in
your own design.

1. **Submit.** The client calls `submit` and includes a key K that it made up itself. The API inserts the
   row as PENDING and returns the job id. The column for K is unique. Why the key: if the answer gets lost
   in the network, the client sends the same call again. The second insert fails because of the unique
   column, and the API returns the id of the job that already exists. So a repeated submit never creates
   a second job. A key used like this is an **idempotency key**. [Section 9]
2. **Claim.** A worker is waiting in a long-poll. The API runs the conditional write of 3.4. The row is
   now RUNNING with attempt 1, owner w7, and a lease of 30 seconds.
3. **Run.** The worker starts the job as a separate process, so that a crash of the job does not take the
   worker down with it. A separate thread in the worker sends the heartbeat every 10 seconds and uploads
   new pieces of the log.
4. **Checkpoint.** The job calls `save_checkpoint`. The worker writes the bytes to the object store and
   sets `checkpoint_ref` with the condition `attempt = 1`.
5. **Finish.** The worker writes the output into `out/{id}/attempt-1/`. Then it sets the state to
   SUCCEEDED and `result_ref` to that folder, again with the condition `attempt = 1`. This one write makes
   the result official.
6. **Read.** The client asks for the status, sees SUCCEEDED, and reads the output from the object store.

## Failure drill

Go through the parts one by one and let each of them fail. For each failure say three things: what is
observed, what the system does, and why the result is still correct.

**A worker dies in the middle of a job.** Its heartbeats stop. After 30 seconds the lease has expired. The
reaper sets the row to PENDING. Another worker claims it as attempt 2 and continues from the last
checkpoint. The loss is the work since that checkpoint.

**A worker finishes the job and dies before it reports.** The row still says RUNNING, so the same thing
happens: the lease expires and the job runs again. The system cannot avoid this, because it cannot tell
"died just before the end" from "died just after the end". So any job may be executed more than once.
This is called **at-least-once execution**. It is safe only because a second execution changes nothing.
An operation with that property is **idempotent**. Here that holds for three reasons:

- Each attempt writes into its own folder, so attempt 2 never writes into files of attempt 1.
- Only one attempt can make its result official, because that write has the attempt number as its
  condition.
- A job that calls another service sends an id built from the job id and the step, for example
  `job-7/step-3`. The id is the same in every attempt, so the other service can recognise the repeat and
  ignore it.

The sentence to say: "Execution is at least once, the effects are idempotent, and together that gives the
effect of exactly once." [Section 8]

**A worker freezes for two minutes and then continues.** This is 3.6. Its writes carry attempt 1, the row
is at attempt 2, and no row changes. The worker notices that and stops its job.

**An API server dies during a submit.** The client gets no answer and sends the submit again with the same
key K. Either the first insert had happened, and the client now gets the existing id, or it had not, and
the job is created now. In both cases there is exactly one job.

**The reaper dies.** Jobs that are running continue, and workers still claim PENDING jobs. But no expired
lease is noticed any more. So a second copy of the reaper stands by. Only one of the two may be active,
and they decide that with a lease of their own.

**The database is down.** No job can be claimed and no state can change. Jobs that are already running
keep running, and their workers keep trying to report. A copy of the database, called a **replica**,
takes over.

**One job crashes every worker that runs it,** for example by using all the memory. The attempt number
goes up at the claim, before the job runs. So the count rises even though no worker lives long enough to
report a failure. After 3 attempts the job is set to FAILED, where a person can look at it. Without that
limit the job would kill workers forever.

**A user cancels.** The API sets `cancel_requested` in the row. The worker learns of it in the reply to
its next heartbeat. It asks the job to stop. If the job has not stopped after a short wait, the worker
kills the process. The state becomes CANCELLED.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [14] Why do you need that queue? Could the database do it alone?
- [22] A worker finished the job, and died before it told anyone. Walk me through it.
- [27] One team submits 50,000 jobs at 9 am. What do the other teams see?
- [33] The worker did not die. It was paused for two minutes. Now what?
- [38] Jobs per day go up 100 times. What breaks first?

## Answers to the curveballs

**"Why do you need that queue? Could the database do it alone?"** Yes, and it should. Workers claim rows
directly, and at 1.2 jobs per second the database is nowhere near its limit. A separate queue would be a
second system that can disagree with the database. If the rate grew a thousand times I would add one, but
a message would only be a hint that a job may be ready, and the worker would still do the claim on the
database. (See 3.10.)

**"A worker finished the job and died before it told anyone. Walk me through it."** This is the second
case of the failure drill. Say the steps in order: the row still says RUNNING, the lease expires, the
reaper sets PENDING, another worker runs the job again, and that is safe for the three reasons given
there.

**"One team submits 50,000 jobs at 9 am. What do the other teams see?"** Without a fairness rule they
would wait for hours. With round-robin over the teams, another team's job is picked on the next turn, so
it starts within seconds of a slot becoming free. The limit on running jobs per team also keeps the big
team from holding every slot. The big team's jobs still all run, only more slowly. (See 3.9.)

**"The worker did not die. It was paused for two minutes. Now what?"** Its lease expired and the job was
claimed again as attempt 2. When the first worker continues, each of its writes carries attempt 1 and
changes no row. It sees that and stops. Nothing it did becomes official. One more point to add: a call
that it made to another service during the overlap is covered by the id built from the job id and the
step. (See 3.6.)

**"Jobs per day go up 100 times. What breaks first?"** The heartbeat writes: 140 per second become 14,000,
which is more than one database machine handles. Three fixes, in the order of effort. Send heartbeats
less often. Keep heartbeats in the memory of the API servers and write to the database only now and then.
Split the jobs over several databases by team. After that the next limit is the reaper, because a single
process that scans all the jobs becomes too slow, so the jobs are divided among several reapers.

## More follow-ups to answer aloud

Candidates report these follow-ups for job systems. The mock tool does not ask them. Answer each one
aloud in about two minutes, then compare.

**"Some jobs must run every night at 2 am. What do you add?"** A second table with one row per schedule.
The row holds what to run, the rule ("every day at 02:00") and `next_run_at`. A small loop looks for rows
whose `next_run_at` has passed. For each, it inserts a job row and moves `next_run_at` to the next time,
both in one transaction. The idempotency key of that job is the schedule id plus the planned time. So two
copies of the loop, or a restart, cannot create the same run twice. After that, the job is an ordinary job.

**"The loop was down from 2 am to 5 am. What happens to the run that was missed?"** There are three
possible rules: run it once now, run every missed time, or skip it. Which is right depends on the job. A
nightly report should run once now. A "refresh every 5 minutes" job should run once, not 36 times. So the
rule is a field of the schedule, and "run once" is the default.

**"You added a queue, and it lost all its messages. How do you recover?"** Nothing is lost. A job counts
as accepted at the moment its row is written, and that happens before the API answers. A message in the
queue was only a hint that a job may be ready. So a sweeper process reads all PENDING rows whose
`run_after` has passed and sends a new message for each. Sending one message twice is harmless, because
the worker still has to win the claim on the database. (See 3.10.)

**"One job crashes every worker that runs it."** Such a job is called a *poison job*. The attempt number
goes up at the claim, before the job runs, so a crash still counts. After 3 attempts the job becomes
FAILED with the reason "attempt limit", and it stays there for a person to look at. Without that limit
it would take down one worker after another, forever. Keep the last error and the names of the workers
in the row, so that a person can tell a bad job from a bad machine.

**"The system was down for an hour. Now 4,000 jobs are waiting. What happens when it comes back?"** The
number comes from 1.2 jobs per second × 3,600 seconds. Workers pull jobs, and each worker only claims as
many as it has free slots. So the workers cannot be flooded. Three things still need care. Failed jobs
come back at different times, because `run_after` adds a random extra wait. The fairness rule still
applies, so one team's backlog does not block the others. And the number of workers should follow the
age of the oldest PENDING job, not the CPU load, because waiting jobs are what the users feel.

**"How do you release new worker code while 6-hour jobs are running?"** A worker that is told to shut
down first stops claiming. Waiting for its jobs to finish could take 6 hours, so it does not wait: each
job saves a checkpoint, and the worker sets the job back to PENDING. Another worker continues from the
checkpoint. Replace a few workers at a time, so that most of the capacity stays up. One more point: old
code wrote the checkpoint and new code reads it. So a checkpoint carries a format version, and new code
must be able to read the previous one.

**"A job needs a GPU. The worker that claims it has none."** The job row says what the job needs, for
example a GPU or 64 GB of memory. A worker says what it has when it claims, and the claim only matches
jobs that fit. A job that fits no worker would wait forever, so a job that is PENDING for too long with
no matching worker raises an alarm. If a job needs a large image (the packaged program and its files),
fetching it takes minutes. So prefer a worker that already has that image, and send heartbeats during
the fetch so that the lease does not run out.

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

- Stated 2 or 3 key requirements in the first 5 minutes, and stated non-goals
- Gave two numbers (submit rate, jobs running at once) with the method
- Drew a state machine with attempt numbers
- Claim is a conditional write with one winner
- Lease plus heartbeat, and said a lease alone is not safe
- Fencing token (attempt number) on every worker write
- Idempotency key on submit
- At-least-once execution plus idempotent effects, said in those words
- Checkpoint and resume for long jobs
- Traced one job from submit to result
- Fairness between teams
- Named what breaks first at higher scale (heartbeat writes on the job store)
- Asked before assuming, and took the nudges
