# Distributed job execution

The round: an ambiguous ask ("run long jobs reliably on many workers") that you turn into 2 or 3 key
requirements, then control plane, workers, transport, state, one request end to end, and what happens
when each part dies.

## The picture to be able to draw in 3 minutes

```
 client ──submit(job, idempotency_key)──▶ API (stateless, N copies)
    ▲                                        │ insert row PENDING
    │ status: poll / long-poll / stream      ▼
    │                                   JOB STORE (database = source of truth)
    │                                        ▲            ▲
    │                        claim + lease   │            │ expire leases, retry, timeouts
    │                                        │        REAPER / SCHEDULER (leader or partitioned)
    │                                   WORKERS (pull) ── heartbeat every 10 s ──▶ API
    │                                        │
    └──── logs / results ◀── OBJECT STORE ◀──┘  (checkpoints, logs, output)
```

Five boxes: API, job store, scheduler/reaper, workers, object store. Add a queue only when you can say
why (see "Queue or database").

## State machine

```
PENDING ──claim──▶ RUNNING ──ok──▶ SUCCEEDED
   ▲                 │ ├──error, attempts left──▶ PENDING (after backoff)
   │                 │ ├──error, no attempts────▶ FAILED (dead letter)
   └──lease expired──┘ └──cancel requested──────▶ CANCELLED
```

Job row: `id, idempotency_key (unique), spec, state, attempt, owner, lease_until, run_after,
checkpoint_ref, result_ref, cancel_requested, created_at, updated_at`.

Every transition is one **conditional write**: "set state = B where id = X and state = A and attempt = N".
If zero rows change, someone else won. This is compare-and-set, and it removes most races.

## Lease, heartbeat, fencing

- **Claim**: `set state=RUNNING, owner=w, attempt=attempt+1, lease_until=now+30s where id=? and state=PENDING`.
  Only one worker can win.
- **Heartbeat**: every 10 s the worker extends the lease: `... where id=? and attempt=?`. The reply can
  carry "cancel requested" or "you lost the lease, stop".
- **Reaper**: finds `RUNNING and lease_until < now`, moves the job to PENDING (or FAILED when attempts are
  used up).
- **The lease only proves liveness, not safety.** A paused worker (long GC, network partition) can wake up
  after its lease expired and still write. So:
- **Fencing token**: the `attempt` number. Every write that the worker makes (complete, checkpoint, output
  commit) carries it, and the store rejects a token that is not the current one.
- Use the clock of the control plane for `lease_until`. Do not trust worker clocks.

## The critical question

> A worker finishes the job and dies before it reports completion. What happens?

1. The lease expires. The reaper moves the job to PENDING. A second worker runs it again.
2. So delivery is **at least once**. Exactly-once execution is not possible. You get exactly-once
   *effects* from at-least-once execution plus idempotent effects.
3. Make effects idempotent:
   - **Output**: write to `out/{job_id}/attempt-{n}/`, then one atomic commit step (rename, or a conditional
     write of `result_ref`). The second attempt sees a committed result and stops.
   - **External calls**: send an idempotency key derived from `job_id` and the step (not from the attempt),
     so the other side removes the duplicate.
   - **Completion**: `set state=SUCCEEDED where id=? and attempt=?`. A late report from attempt 1 is rejected.
4. For long jobs, add **checkpoints**, so the second attempt starts from the last checkpoint and not from zero.

## Push or pull

| | Pull (workers ask for work) | Push (scheduler assigns work) |
|---|---|---|
| Backpressure | Natural: a full worker does not ask | Scheduler must track the capacity of every worker |
| Network | Workers only make outbound calls | Control plane must reach workers |
| Latency | Poll interval (fix with long-poll) | Low |
| Placement | Weak (worker takes what is next) | Strong: bin-packing, GPU type, data locality |
| Failure | A dead worker simply stops asking | Scheduler must notice and reassign |

Default answer: **pull with long-poll**. Move to push when placement matters (GPUs, memory, locality).

## Queue or database

- **Database as the queue** (`select ... for update skip locked`): one source of truth, transitions are
  transactional, easy to query. Good to thousands of claims per second. Start here.
- **Separate queue** (log or broker): higher throughput and fan-out. But now there are two systems that can
  disagree. Rule: the database holds the truth, the queue only carries a hint ("job X may be ready"), and
  the worker still does the conditional claim on the database.
- Broker visibility timeouts are made for short tasks. For jobs of hours, the worker must keep extending,
  which is the same lease and heartbeat again.
- Write to the database and the queue together with the **outbox pattern**: insert the job and an outbox
  row in one transaction, and a relay publishes outbox rows. A duplicate message is harmless because of the
  conditional claim.

## Retries

- Classify: **transient** (timeout, 429, 503, worker lost) → retry. **Permanent** (bad input, 4xx, user code
  raised) → fail at once.
- Exponential backoff with jitter, a maximum number of attempts, then a dead-letter state that a person can
  inspect and re-run.
- A **poison job** kills every worker that takes it. Count attempts on claim, not on failure report.
- Separate budgets: "worker lost" should not use up the budget for "user code failed".
- Timeouts at three levels: per heartbeat (liveness), per step (progress), per job (total).

## Inside one worker (the multithreading part)

- N slots, a thread pool or one process per job. **Process per job** gives isolation: a crash or memory
  leak kills one job, not the worker.
- The **heartbeat runs in its own thread**, apart from the work. Danger: the work thread hangs and the
  heartbeat thread still says "alive". Fix: the heartbeat carries a progress counter, and the control plane
  also enforces a step timeout.
- Shared state between the heartbeat thread and the work thread (the cancel flag, the lost-lease flag,
  progress) needs a lock or atomic values.
- Bounded local queue. A full worker stops polling. That is the backpressure.
- **Graceful drain** on SIGTERM: stop polling, checkpoint, release leases (so the job does not wait for
  expiry), exit.
- **Cancel**: cooperative first (flag seen at the next heartbeat or checkpoint), then a hard kill after a
  grace period.

## Client and server

- `POST /jobs` with an idempotency key → `202` and a job id, at once. Never hold a request open for hours.
- Status: polling (simple, wasteful), long-poll (good default), server-sent stream (for live logs), or a
  webhook on completion (needs its own retries).
- Logs and partial output: an **append-only stream with offsets**. The client reconnects with "from offset
  N". If a step is retried, mark the stream so the client can rewind and show the new output.

## Scaling and what breaks first

1. **Job store**. Write load = claims + heartbeats + transitions. Heartbeats are most of it.
   Fixes: longer heartbeat interval, keep heartbeats in memory or a cache and write the database only on
   lease extension, partition by tenant or by hash of job id.
2. **Scheduler**. Make it stateless over the store, or partition the job space, or elect a leader (one
   active, lease-based, and fence its writes too).
3. **Hot tenants**. Per-tenant quotas and fair queues, or one tenant starves the rest.
4. **Workers**. Autoscale on queue age (oldest PENDING job), not on CPU.
5. **Thundering herd** after an outage: jitter the retries and limit the rate of re-admission.

## What dies, and what happens

| Dies | Effect | Recovery |
|---|---|---|
| Worker | Its jobs stop | Lease expires, reaper requeues, new attempt starts from the checkpoint |
| Worker is slow, not dead | Two attempts run at once | Fencing token rejects the old one's writes |
| API node | In-flight requests fail | Client retries with the same idempotency key |
| Scheduler/reaper | No expiry, no retries. Running jobs continue | Standby takes the leader lease and scans the store |
| Job store | Nothing can change state | Replicated database with failover. Workers keep running and buffer heartbeats and results |
| Network between worker and control plane | Worker cannot heartbeat | Worker stops work when it cannot renew for longer than the lease (self-fencing) |
| Whole region | All of the above | Jobs are in the store. Start workers elsewhere, resume from checkpoints in the object store |

## A lesson worth quoting

A public engineering write-up from a team that runs coding agents for hours tells this story: the first
design was work-stealing (worker nodes pick up a task and loop it to the end). It was fragile, about 90%
reliable. They were about to build retries, scheduling across machines and durability themselves, and
moved to a **durable execution engine** (a workflow engine that records each step, so a workflow continues
on another machine after a crash). Reliability went past 99%. Two further changes:

- Many **short workflows** that each end after one task, not one workflow that lives forever. Upgrades of
  the code are easier.
- Each tool call, sub-task and model call is its own **activity** with its own timeout and retry policy.
- They separated three kinds of state: the **loop** (in the engine), the **machine** (a VM that can
  hibernate, resume, be replaced), and the **conversation** (an append-only store that streams to clients).

Know the idea, so you can offer it as the "buy" option against the "build" design above.
