Q: Draw the five boxes of a job system.
A: API, job store (database, source of truth), scheduler/reaper, workers, object store.

Q: A worker finishes a job and dies before it reports. What happens?
A: The lease expires, the job is requeued and runs again. So execution is at least once. It is safe
because effects are idempotent: output per attempt with an atomic commit, external calls with a key from
the job id, completion as a conditional write on the attempt number.

Q: What is a lease, and why is it not enough?
A: A claim that expires unless renewed by heartbeat. It detects dead workers. But a paused worker can wake
after expiry and still write, so every write also needs a fencing token.

Q: What is a fencing token?
A: A number that grows with each new owner (the attempt number). Every write carries it and the store
rejects an old one.

Q: How do two workers not take the same job?
A: The claim is one conditional update: set RUNNING where state is PENDING. Only one update changes a row.

Q: How do you stop a duplicate submit?
A: The client sends an idempotency key. The store has a unique constraint on it. A retry returns the
first job's id.

Q: Push or pull, and why?
A: Pull with long-poll by default: natural backpressure, workers need no inbound network, a dead worker
simply stops asking. Push when placement matters (GPUs, bin-packing, locality).

Q: Can exactly-once execution be done?
A: No. You get at-least-once execution, and you make the effects idempotent so the result is as if once.

Q: Database as the queue, or a separate queue?
A: Start with the database: one source of truth and transactional transitions. Add a queue for throughput,
but only as a hint. The worker still does the conditional claim on the database.

Q: Which errors do you retry?
A: Transient ones: timeouts, 429, 503, worker lost. With exponential backoff and jitter, a maximum number
of attempts, then a dead-letter state. Permanent errors (bad input, user code error) fail at once.

Q: What is a poison job and how do you contain it?
A: A job that kills every worker that takes it. Count attempts at claim time, not at failure report, and
stop after a limit.

Q: The work thread hangs but the heartbeat thread is alive. How do you notice?
A: The heartbeat carries a progress counter, and the control plane has a step timeout.

Q: What does a worker do on SIGTERM?
A: Stop polling, checkpoint, release its leases so jobs do not wait for expiry, exit.

Q: How does a client learn the status of a job that runs for hours?
A: Submit returns a job id at once. Then polling, long-poll, a stream with offsets for logs, or a webhook.

Q: What breaks first when load grows 100 times?
A: Writes to the job store, mostly heartbeats. Move heartbeats to memory or a cache, lengthen the interval,
partition the store.

Q: The scheduler dies. What happens to running jobs?
A: They keep running. No expiry and no retries until a standby takes the leader lease and scans the store.

Q: The worker cannot reach the control plane. What should it do?
A: Stop the work when it could not renew for longer than the lease. It fences itself.

Q: On what signal do you autoscale workers?
A: Age of the oldest pending job (or queue depth), not CPU.

Q: What is durable execution?
A: The engine records each finished step of a workflow. After a crash another machine replays the history
and continues from the next step.

Q: How is a long job made cheap to retry?
A: Checkpoints in the object store, referenced from the job row. A new attempt starts from the last one.

Q: How do you keep one tenant from starving the others?
A: Per-tenant caps on running jobs and round-robin (or weighted fair) choice among tenants with pending work.
