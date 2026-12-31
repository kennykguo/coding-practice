# Key: Long job runner

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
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

## Requirements
The three to say aloud:
1. An accepted job is never lost and always reaches a final state.
2. A machine that dies does not lose more than a few minutes of work (checkpoints), and a job that runs
   twice leaves one correct result.
3. Status and logs are available at any time. One team cannot starve the rest.

Not goals (say so): job dependencies, GPUs, strict ordering, running arbitrary untrusted code safely.

## Estimates
- Submit: 100,000/day ≈ 1.2/s. A burst of 10,000 in one call.
- Running at once: 1.2/s × 1,200 s ≈ 1,400. With 4 slots per worker and headroom: ~450 workers.
- Heartbeats every 10 s: 140 writes/s. One database is enough. Say what changes at 100×.

## Design
```
client ─▶ API ─▶ JOB STORE (database) ◀─ REAPER/SCHEDULER
  ▲                  ▲  claim, heartbeat, complete
  │                  │
  └─ status/logs   WORKERS (long-poll) ─▶ OBJECT STORE (output, checkpoints, logs)
```
- API: `submit(spec, idempotency_key) → job_id`, `status(id)`, `cancel(id)`, `logs(id, from_offset)`.
- Job row: `id, key, tenant, spec, state, attempt, owner, lease_until, run_after, checkpoint_ref, result_ref, cancel_requested`.
- States: PENDING → RUNNING → SUCCEEDED / FAILED / CANCELLED. RUNNING → PENDING on lease expiry.
- Workers pull with long-poll. Claim is a conditional update, so one winner.
- Fair choice of next job: round-robin over tenants that have PENDING jobs, each with a cap on running jobs.
- Database as the queue first. A broker is a later optimization, and then only as a hint.

## One request end to end
1. Client `submit` with key K. API inserts the row PENDING (unique on K). Returns the id. A retry of the
   same call returns the same id.
2. Worker long-polls. API runs the claim: `state=RUNNING, attempt=1, owner=w7, lease_until=now+30s where state=PENDING`.
3. Worker starts the job in a child process. A heartbeat thread extends the lease every 10 s and uploads
   log chunks.
4. The job calls `save_checkpoint(bytes)`. The worker writes it to the object store and sets
   `checkpoint_ref where id=? and attempt=1`.
5. Job ends. Worker writes output to `out/{id}/attempt-1/`, then `state=SUCCEEDED, result_ref=... where id=? and attempt=1`.
6. Client polls status, sees SUCCEEDED, reads the output.

## Failure drill
- Worker dies mid-job → lease expires in 30 s, reaper sets PENDING, attempt 2 starts from the checkpoint.
- Worker finishes, dies before reporting → runs again. Safe because output is per attempt and the commit is
  conditional. Calls to other services carry a key from the job id and step.
- Worker frozen for 2 minutes, then continues → its `where attempt=1` writes change zero rows. It stops.
- API node dies during submit → client retries with K. No duplicate job.
- Reaper dies → running jobs continue. Standby takes over with a leader lease.
- Database down → nothing can be claimed. Workers keep running and retry reports. Replica is promoted.
- Job crashes every worker (uses all memory) → attempt count rises on claim. After 3: FAILED, visible.
- User cancels → flag in the row, worker sees it in the heartbeat reply, signals the process, then kills.

## Curveballs
- [14] Why do you need that queue? Could the database do it alone?
- [22] A worker finished the job, and died before it told anyone. Walk me through it.
- [27] One team submits 50,000 jobs at 9 am. What do the other teams see?
- [33] The worker did not die. It was paused for two minutes. Now what?
- [38] Jobs per day go up 100 times. What breaks first?

## Rubric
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
