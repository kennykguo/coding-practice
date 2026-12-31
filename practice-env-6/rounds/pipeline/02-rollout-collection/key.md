# Key: Rollout collection

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
- scale, how many, tasks, volume | A million tasks. Each is used once. The trainer wants 8 attempts per task, as a group.
- how long, duration, rollout, steps | An attempt takes about 10 minutes and 30 model calls. Some take 40 minutes.
- trainer, consume, batch, rate, step | The trainer takes a batch of 256 groups per training step, about one step every 3 minutes.
- stale, policy, weights, version, on-policy | The model weights change after every step. Attempts made with old weights are worth less. Older than 4 steps is too old.
- inference, model server, gpu | A separate service serves the current weights. Its capacity is fixed: about 2,500 requests per second.
- sandbox, environment, machine | A sandbox platform gives you an isolated machine per attempt, with snapshots. Assume 60,000 at once.
- fail, broken, flaky, crash | Maybe 5 percent of attempts fail for infrastructure reasons. Some tasks have flaky tests.
- reward, verif, test, grade | Tests run after the attempt. The agent must not be able to change them.
- group, complete, partial | A group is only useful when all 8 attempts are there.
- restart, checkpoint, trainer dies | The run lasts weeks. Any part will fail at some time.

## Requirements
1. Keep the trainer fed: about 256 complete groups every 3 minutes, without large swings.
2. Keep samples fresh: bound the age of the weights that produced them.
3. Infrastructure failures never become reward, and a restart of any part does not lose finished groups.

## Estimates
- Demand: 256 groups × 8 = 2,048 attempts per 180 s ≈ 11.4 attempts finishing per second.
- In flight: 11.4 × 600 s ≈ 6,800 attempts → 6,800 sandboxes. Far below 60,000.
- Model calls: 6,800 in flight, one call per 20 s → 340 requests/s. Below 2,500.
- So nothing binds at this demand. The limit is **staleness**: an attempt takes 10 minutes = more than 3
  training steps. That is already near the limit of 4. Long attempts (40 min) are always too old.
- Total: 1M tasks ÷ 256 per step = 3,900 steps × 3 min ≈ 8 days.

## Design
```
TASK POOL ─▶ RECONCILER (slots: group × 8 attempts, state per slot) ─▶ ROLLOUT WORKERS
                  ▲   │ admission: how many groups to start now            │        │
                  │   ▼                                                 SANDBOX   INFERENCE (weights vK)
            TRAINER ◀─ GROUP STORE (complete groups, tagged with weights version) ◀─ VERIFIER (clean copy)
                  └─▶ WEIGHT STORE ─▶ inference servers load vK+1
```
- A **reconciler** owns the lifecycle of every sample slot: PENDING → RUNNING → VERIFYING → DONE, or
  INFRA_FAILED → retry. It decides how many groups to start, from the trainer's consumption rate and the
  staleness bound.
- Every attempt records the weights version of each model call. The trainer drops or down-weights groups
  that are too old.
- Inference servers can switch to new weights **in the middle** of an attempt, so later steps are fresher.
- Verifier runs on a snapshot of the sandbox, with the tests copied in from outside.
- Group store is durable shared storage. A group is written once, when all 8 are verified.
- Trainer, environments, inference and evaluation are four services. Each scales and fails alone.

## One request end to end
1. Reconciler sees the buffer is below target, starts group G for task T: 8 slots.
2. A rollout worker claims a slot, gets a sandbox from the snapshot of T's environment.
3. Loop: call inference (current weights), run the tool in the sandbox, 30 times. Deadline 20 minutes.
4. Snapshot the sandbox. Verifier restores it, adds the hidden tests, runs them, returns the reward.
5. Slot DONE. When 8 of 8 are DONE, the group is written to the group store with its versions.
6. Trainer reads 256 groups, takes a step, publishes weights v+1. Inference servers load them.

## Failure drill
- Sandbox dies mid-attempt → INFRA_FAILED, new attempt in the same slot. Not a reward of zero.
- Attempt finished, verifier crashed → the sandbox snapshot still exists, so run the verifier again. Do
  not redo the 10-minute attempt.
- One of 8 attempts keeps failing → retry up to 3 times, then drop the whole group and the task (or accept
  smaller groups if the algorithm allows it: ask).
- Inference service down → attempts pause and retry their calls. The reconciler stops starting groups.
  The trainer waits. Nothing is failed.
- Trainer crashes → restart from the last weight checkpoint. Finished groups are in the group store and
  the reconciler decides which are still fresh enough.
- Reconciler crashes → slot state is in a durable store. A new one reads it and continues.
- A task's tests are flaky → check each task before training: the reference solution must pass 5 of 5.
  Remove tasks that do not.
- The model learns to edit the tests → it cannot: tests are added after the attempt, on a clean copy.
- Trainer slower than producers → the buffer fills, samples go stale. The reconciler lowers admission.
  This is backpressure by staleness.

## Curveballs
- [14] How many sandboxes do you need? And how many model calls per second?
- [20] If compute is not the limit, what is?
- [25] The attempt ran for ten minutes, then the grading step crashed. What do you redo?
- [30] Five percent of attempts die because of infrastructure. What reward do they get?
- [35] The trainer crashes at step 2,000 of 3,900.
- [39] I give you ten times the sandboxes. Does training get faster?

## Rubric
- Stated 2 or 3 key requirements early
- Estimated attempts in flight and model calls per second from the trainer's demand
- Found that staleness, not compute, is the limiting factor
- A central owner of sample state (reconciler) with admission control
- Weights version recorded on samples
- Infrastructure failure separated from task failure
- Verification outside the agent's reach
- Checkpoint at more than one level (attempt snapshot, group, weights)
- Group is complete or absent
- Services decoupled so one outage pauses and does not kill
- Screening of flaky tasks before training
- Traced one group end to end
- Asked before assuming, and took the nudges
