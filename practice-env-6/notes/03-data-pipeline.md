# ML data pipeline platform

The round: a pipeline in service of researchers. Expect end-to-end throughput, one external service with
limits, failure and recovery, a task that fails halfway, and "do not redo work".

## The picture

```
 researcher ── config (inputs, stages, versions) ──▶ CONTROL PLANE ──▶ RUN + MANIFEST of shards
                                                          │
 INPUT (object store, immutable)                          ▼
   └─▶ [split into shards] ─▶ stage A ─▶ stage B (external API) ─▶ stage C ─▶ [merge] ─▶ DATASET vN
              bounded queues between stages            │
                                                 RATE LIMITER (shared)
        RESULT CACHE: key = hash(input, stage code version, params)   METADATA: lineage, metrics, cost
```

## Unit of work

- Split the input into **shards** (for example 1,000 examples each). The shard is the unit of retry and of
  checkpoint. The **item** is the unit of the cache.
- Small shards: cheap to redo, more bookkeeping. Large shards: the reverse. Choose so that one shard takes
  a few minutes.
- Each stage is a **pure function** of (input shard, code version, params). Then a re-run is safe.

## Do not redo work

Three layers. Say all three.

1. **Run manifest**: one row per (stage, shard): `PENDING / RUNNING / DONE / FAILED`, output path. Resume =
   "run every shard that is not DONE". A pipeline that died at 90% redoes at most the shards in flight.
2. **Atomic output**: a stage writes `tmp/{run}/{stage}/{shard}/{attempt}` and then renames to the final
   path and marks DONE. A half-written file is never visible. The final path is deterministic, so two
   attempts cannot make two outputs.
3. **Content-addressed cache**: per item, `key = hash(item content, model version, prompt version, params)`
   → result. This saves work **inside** a failed shard, **across** runs, and when a researcher changes a
   later stage only. For an expensive external call, write each result to the cache as it arrives.

Change one stage → only that stage and the stages after it have new keys. Everything before is a cache hit.

## The external service with limits

- Limits come in several units at once: requests per minute, tokens per minute, concurrent requests.
  Find which one binds (see `04-numbers.md`).
- **One shared limiter** for all workers, or N workers will each believe they have the whole budget.
  Options: a central token-bucket service that hands out small leases of tokens in batches (few network
  calls), or a fixed share per worker (simple, wastes budget when workers are idle).
- **Adapt**: on 429, obey `Retry-After`, back off with jitter, and reduce the rate (additive increase,
  multiplicative decrease). Read the remaining-quota headers when the service sends them.
- **Backpressure**: bounded queues between stages. When stage B is slow, stage A blocks and does not fill
  memory or disk.
- **Concurrency needed** = rate × latency. 50 requests/s at 2 s each = 100 requests in flight.
- **Priorities**: two researchers share one quota. Per-user or per-run shares, and a small reserved share
  for interactive test runs.
- **Batch endpoint**: when the service has an offline batch mode (cheaper, hours of delay), offer it for
  runs that are not urgent. Trade-off: cost and limits against latency.
- **Circuit breaker**: when the service is down, stop sending, keep the queue, pause the run. Do not burn
  the retry budget of every item.

## Half-way failures

| Failure | Answer |
|---|---|
| Worker dies in the middle of a shard | Lease expires, shard is retried. Items already in the cache are free. |
| One bad item (too long, bad encoding, refused) | Per-item status. Send to a quarantine output with the reason. Do not fail the shard. |
| Too many bad items | Stop the run when the failure fraction passes a limit (for example 2%). Something is wrong upstream. |
| Service returns malformed output | Validate the output. Treat as transient for N tries, then quarantine. |
| Pipeline code has a bug found at 60% | Fix, raise the stage version. The cache misses for that stage, hits for the earlier ones. |
| Merge step fails | Merge reads only DONE shards and is idempotent: it writes a new dataset version or nothing. |
| Duplicate execution of a shard | Same deterministic output path and atomic rename: the second writer loses or overwrites with equal bytes. |

"Exactly once" here means: at-least-once execution, idempotent writes.

## Throughput reasoning (say it in this order)

1. Items in, and the size of one item.
2. Rate of each stage per worker, and its limit (CPU, GPU, external quota, I/O).
3. The **bottleneck** is the slowest stage. Total time ≈ items ÷ bottleneck rate.
4. Add workers to the other stages only until they match the bottleneck. More is waste.
5. Ways to move a bottleneck that is an external quota: cache, deduplicate inputs first, cheap filter
   first (a small model or a rule removes 80% before the expensive call), shorter prompts, batch endpoint,
   ask for more quota.

## What researchers need

- **Reproducible**: a dataset version is immutable and records its lineage: input version, code commit,
  config, model versions, seeds. "Which data trained this model?" has an answer.
- **Fast iteration**: a dry run on 1,000 sampled items in minutes, with a cost and time estimate for the
  full run, before the full run starts.
- **Visible**: progress by stage, items per second, failure counts with reasons, money spent.
- **Quality checks as a stage**: schema validation, duplicates, distribution of lengths and scores,
  comparison with the last version. Fail the run on a large shift.
- **Self-service**: a config or a small library, not a ticket to the platform team.

## RL intuitions

- A **rollout** is one attempt at a task: the policy acts in an environment for many steps, then a
  **verifier** (tests, a checker, a judge model) gives a reward. Rollouts are long (minutes), costly, and
  fail for reasons that are not the policy's fault (environment broken, network, timeout).
- **A broken environment is worse than a missing one**: it burns compute and gives a reward that means
  nothing. Verify environments before they enter training. Tell "task failed" from "infrastructure failed"
  and never give reward 0 for the second.
- **Staleness**: samples come from an older policy than the one being trained. More parallel rollouts =
  more throughput and more staleness. A scheduler trades one against the other.
- **Flaky rewards**: tests that sometimes fail. Run the verifier more than once, or filter tasks whose
  reference solution does not pass reliably.
- **Reward hacking**: the policy finds a shortcut (edits the tests). The verifier runs outside the reach of
  the agent, on a clean copy.
- **Decouple**: training, environments, inference and evaluation as separate services that scale and fail
  apart. An outage of inference or environments should pause the trainer, not kill the run.
- **Checkpoint at three levels** (from a public report on large-scale RL infrastructure): the rollout
  (snapshot of the environment, so a recovered rollout can still be verified), the group of rollouts for
  one prompt (written to shared storage, so a restart loads finished groups), and the training step (model
  weights).
- Environment sandboxes at that scale: one small VM per rollout, hundreds of thousands per cluster, more
  than 500 scheduled per second, placement by live CPU, memory and disk pressure because the sandboxes are
  overcommitted, snapshot and fork of filesystem and memory, and live migration when a node has no room.

## An environment-building pipeline (a real, public example of this round's shape)

Goal: turn raw repository checkouts into working training environments, with a model as the worker.

1. **Goal setting**: an agent reads the repository and proposes 10 commands that should work in a correct
   setup, with a description of the expected output.
2. **Setup**: a second agent gets 3 of the 10 as targets and installs and configures until they run.
3. **Verify**: run the 3 commands, compare with the description.
4. On a mismatch, **repeat** stage 2. After **5** tries, **discard** the environment.

Design points it shows: a verification stage with a clear pass rule, a bounded retry, discard instead of
endless repair, and yield (how many inputs become outputs) as the main metric.
