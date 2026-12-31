# ML data pipeline platform

Read this page from top to bottom. It follows one example pipeline from a naive version to a full design.
Each section starts from something that breaks, and adds one part to fix it. Section 14 lists what to
redraw from memory.

Sections 4 and 9 reuse ideas from `02-job-execution.md` (claiming work, leases). They are explained again
here in one or two sentences, so this page can be read alone.

## 1. What the round asks

A **data pipeline** is a sequence of processing steps that turns raw input data into a finished dataset.
Each step is called a **stage**. The users are researchers who need datasets to train and test models.
"Platform" means that many researchers run different pipelines on the same system.

The example for this whole page:

> A researcher has 10 million text examples in files. For each example the pipeline must do three things.
> Stage A cleans the text. Stage B sends it to a model service that returns a quality score. Stage C
> keeps the examples with a high score and writes them out as a training dataset.

Stage B is the hard one. The model service belongs to someone else. One call takes about 2 seconds, every
call costs money, and the service limits how fast you may call it.

The interviewer will push on five things: how long the whole run takes, the limits of the external
service, what happens when something fails, what happens when a task fails halfway, and how to avoid
doing work twice. Say the requirements aloud before you draw:

1. A crash never forces a run to start over. Work that is done stays done.
2. The pipeline uses the external service as fast as it is allowed to, and no faster.
3. A researcher can see what a run is doing, and can reproduce a dataset later.

## 2. The starting point, and why it fails

The simplest version is one script with one loop: for each example, clean it, call the service, check the
score, and append the example to an output file. Four things break:

- **It is far too slow.** 10 million calls of 2 seconds each, one after the other, take 20 million
  seconds. That is 231 days. The work has to run in parallel.
- **A crash loses everything.** The script dies at example 9 million. Nothing records which examples were
  finished, and the output file ends in the middle of a line. The run starts over and pays for 9 million
  calls again.
- **Running many copies at once overloads the service.** Each copy sends as fast as it can. None of them
  knows what the others send, and the service starts to refuse requests.
- **A small change redoes everything.** The researcher changes the score threshold in stage C. The whole
  script runs again, including 10 million calls in stage B whose answers have not changed.

## 3. Split the work into shards

To run in parallel, the input must be cut into pieces. A piece is called a **shard**. With 1,000 examples
per shard, 10 million examples make 10,000 shards. A worker (one of many machines) takes a shard, runs
one stage on it, and writes the output of that shard.

The design uses two sizes of unit, and it helps to name them now:

- The **shard** is the unit of retry. When something fails, a whole shard is run again.
- The **item**, which is one example, is the unit of the cache in section 6.

**How big should a shard be?** With small shards a failure costs little, but there are more records to
keep. With large shards it is the other way round. A good rule: one shard should take a few minutes.

**Running a shard twice must be harmless.** That is true when the output of a stage depends only on three
things: the input shard, the version of the stage's code, and its parameters. It must not depend on the
time of day, on random numbers, or on what ran before. A function with this property is called a **pure
function**. Two runs of the same shard then give the same output, so it does not matter which one is
kept.

## 4. Remember what is done: the manifest

**The problem.** After a crash, nobody knows which shards were finished.

**The fix.** A table with one row for every pair of stage and shard. The row holds a state (PENDING,
RUNNING, DONE or FAILED) and the path of the output. This table is the **run manifest**. A **run** is one
execution of a pipeline on one input. The rows are written when the run is created. The service that
creates and tracks runs is called the **control plane**.

To continue after a crash, run every row that is not DONE. A run that died at 90% redoes only the shards
that were being worked on at that moment.

Workers take shards in the same way as workers take jobs in `02-job-execution.md`. In short: a worker
marks a row as its own with a single write that only one worker can win. The mark expires when the worker
stops sending signs of life, and another worker can then take the shard.

## 5. Never show half a file: atomic output

**The problem.** A worker dies while it writes the output of a shard. Half a file sits at the output
path, and the next stage reads it as if it were complete.

**The fix.** The worker writes to a temporary path first: `tmp/{run}/{stage}/{shard}/{attempt}`. When the
file is complete, the worker renames it to the final path and then marks the row DONE. A rename happens
completely or not at all. Something that happens completely or not at all is called **atomic**. So the
final path holds either a complete file or nothing.

If the storage system has no rename of this kind, the manifest row does the same job: an output counts
only when its row says DONE and points at it.

**The final path is built only from the run, the stage and the shard.** It does not contain the attempt
number or the worker's name. So two attempts at the same shard aim at the same path, and they cannot
leave two different outputs. The second one either finds the file and stops, or replaces it with the same
content.

## 6. Do not pay twice: the cache

**Two problems are left.**

- A worker dies at item 800 of a shard in stage B. The shard is run again, and the first 800 calls are
  paid for a second time.
- The researcher changes stage C and starts a new run. Stage B would call the service for all 10 million
  examples again, although nothing about stage B changed.

**The fix.** Store the result of every expensive call, under a key that is computed from everything that
determines the result:

```
key = hash(text of the item, model version, prompt version, parameters)
```

A **hash** is a function that turns any data into a short fingerprint of fixed length. The same data
always gives the same fingerprint. Before each call, the worker computes the key and looks it up. If a
result is stored under that key, the worker uses it and makes no call. If not, it makes the call and
stores the result at once. "At once" matters: a result that is stored only at the end of the shard is
lost when the worker dies in the middle.

This is called a **content-addressed cache**: the address of a result is computed from the content of the
request, and not from the run, the shard or the position in a file.

**What it gives you.**

- Inside a failed shard: the 800 finished items are found, and only 200 calls are made.
- Across runs: a second run with the same stage B finds everything.
- After a change in one stage: only that stage and the stages after it get new keys. Everything before it
  is found in the cache.
- After a change to stage B itself, for example a new prompt: the prompt version is part of the key, so
  nothing is found. That is correct, because the old answers belong to the old prompt.
- Duplicates in the input: the same text gives the same key, so it is paid for once.

**The three layers together.** When the interviewer asks "how do you avoid redoing work?", name all
three: the manifest (which shards are done), atomic output (a shard's output is whole or absent), and the
cache (which calls are already paid for).

## 7. The whole picture

Be able to draw this in three minutes.

```
 researcher ── config (inputs, stages, versions) ──▶ CONTROL PLANE ──▶ RUN + MANIFEST (one row per stage and shard)

 INPUT (object store, never changed)
   └─▶ [split into shards] ─▶ stage A ─▶ stage B ─▶ stage C ─▶ [merge] ─▶ DATASET version N
                                   bounded queues    │
                                   between stages    ├── RESULT CACHE: key = hash(item, versions, parameters)
                                                     └── RATE LIMITER (shared) ──▶ external model service

 METADATA: where each dataset came from, progress, failures, cost
```

One run from start to end:

1. The researcher submits a config: which input, which stages, which versions.
2. The control plane creates the run and writes the manifest: one PENDING row per stage and shard.
3. Workers take shards. For stage B, each item is first looked up in the cache. For a miss, the worker
   gets permission from the rate limiter (section 8) and then calls the service.
4. Each shard's output is written to a temporary path, renamed, and its row is marked DONE.
5. When every row is DONE, the merge step writes the new dataset version together with a record of where
   it came from.

The **object store** is storage for large files, found by a path. The input files in it are never
changed. If they could change, the same run would give different results on different days.

## 8. The external service and its limits

**8.1 Find the limit that is reached first.** A service usually limits several things at once: requests
per minute, tokens per minute, and the number of requests that are open at the same time. A **token** is
a piece of text, roughly three quarters of a word. Model services count and bill by tokens. Work out how
long the run would take under each limit alone. The limit that gives the longest time is the one you
reach first. `04-numbers.md` does this for the example: by requests the run takes 55 hours, by tokens
125 hours, so the token limit decides. The allowed rate is then about 22 calls per second.

**8.2 Problem: every worker believes that the whole budget is its own.** With 20 workers that each send 22
calls per second, the service gets 440 per second and refuses most of them. The fix is **one limiter
that all workers share**.

The usual algorithm for it is called a *token bucket*. Its "tokens" are permits to send, and they have
nothing to do with the tokens of a model, so this page calls them permits. Picture a bucket of permits.
Permits drip into it at the allowed rate, up to a maximum. Before a worker sends a request, it must take
a permit out. When the bucket is empty, the worker waits. So the total rate can never be higher than the
drip rate.

There are two ways to share it:

- A central limiter service owns the bucket. A worker asks it for permits in batches, for example 100 at
  a time, so that it does not need a network call for every single request.
- Each worker gets a fixed share: the budget divided by the number of workers. This is simpler, but it
  wastes budget whenever some workers have nothing to do.

**8.3 Adapt when the service pushes back.** The service answers an excess request with HTTP status 429,
which means "too many requests". Often the answer carries a header named `Retry-After` with the number of
seconds to wait. Obey it. Then lower your own rate with this rule: after a 429, cut the rate in half.
While everything goes well, raise it by a small fixed step. The name of this rule is *additive increase,
multiplicative decrease*. It finds the real limit even when you do not know it or when it changes. Two
smaller points. Add a random amount to every wait, so that all workers do not come back in the same
instant. This random amount is called *jitter*. And if the service reports your remaining quota in its
answers, read it and slow down before you hit the limit.

**8.4 Problem: a fast stage floods a slow one.** Stage A cleans thousands of items per second. Stage B
handles 22. If A runs at full speed, its output piles up in memory or on disk until something is full.
The fix is a **bounded queue** between the stages, which is a queue with a maximum length. When it is
full, stage A has to wait before it can add more. In this way the slow stage slows down the stage that
feeds it. That effect is called **backpressure**.

**8.5 How many calls are open at once?** Open calls = rate × time per call. At 22 calls per second and
2 seconds per call, 44 calls are open at any moment. That needs 44 connections, which a handful of
workers can hold. So adding workers to stage B does nothing. The limit is the quota, not the machines.

**8.6 Problem: two researchers share one quota.** One starts a run of five days, and the other one's
short test waits behind it. The fix: give every user or every run a share of the permits, and keep a
small share in reserve for short interactive tests.

**8.7 A cheaper mode for runs that can wait.** Some services have an offline **batch mode**: you hand in a
file of requests and get the results some hours later, at a lower price and often under separate limits.
Offer it for runs that are not urgent. The trade is cost and limits against waiting time.

**8.8 Problem: the service is down.** Every call fails. If each item simply retries, each item uses up
its attempts, and millions of items end up FAILED although nothing is wrong with them. The fix is a
**circuit breaker**: after many failures in a row, stop sending completely, keep the queued work, and
pause the run. Send one test request now and then. When it succeeds, continue. No item loses attempts
during the outage.

## 9. Failures halfway through

One term first. A **quarantine** is a separate output where bad items go, each with the reason. The run
continues, and a person can look at them later.

| What fails | What to do | Why |
|---|---|---|
| A worker dies in the middle of a shard | The shard is run again by another worker | Its mark on the row expired. The items it had finished are in the cache and cost nothing |
| One item is bad (too long, broken encoding, refused by the service) | Record a status per item and send the bad item to the quarantine. The shard still succeeds | One bad item must not block 999 good ones |
| Very many items are bad | Stop the run when the share of failures passes a limit, for example 2% | That many failures mean that something before this stage is wrong. Continuing wastes money |
| The service returns output in the wrong format | Check every output. Retry a few times, then quarantine the item | A bad answer is usually a passing problem |
| A bug in the pipeline code is found at 60% | Fix it and raise the version of that stage | The cache finds nothing for that stage, as it should, and still finds everything for the stages before it |
| The merge step fails | Run it again | The merge reads only DONE shards, and it writes a complete new dataset version or nothing |
| The same shard is run twice | Nothing special | Both attempts aim at the same final path, and the rename is atomic |

When someone asks for "exactly once": every shard may be executed more than once, and every write is
built so that a second execution changes nothing. An operation with that property is called
**idempotent**. Together they give the same result as one execution.

## 10. How long will it take?

Say the reasoning in this order. The speeds for stages A and C below are made-up example values.

1. **The size of the input.** 10 million items of about 1,500 tokens each.
2. **The rate of each stage, and what limits it.** Stage A: 5,000 items per second per worker, limited by
   CPU. Stage B: 22 items per second in total, limited by the quota. Stage C: 10,000 items per second,
   limited by CPU.
3. **The slowest stage decides.** It is called the **bottleneck**. Total time is about the number of
   items divided by the rate of the bottleneck: 10 million ÷ 22 per second ≈ 125 hours.
4. **Give the other stages only enough workers to keep up with the bottleneck.** One worker is already
   far more than stages A and C need. More workers there would be waste.
5. **If the bottleneck is an external quota, these are the ways to move it:**
   - The cache: never pay for the same call twice.
   - Remove duplicate inputs before the expensive stage.
   - Put a cheap filter in front: a simple rule or a small model that removes, say, 80% of the items
     before the expensive call.
   - Shorter prompts, when the token limit is the one that decides.
   - The batch mode.
   - Ask the service for more quota.

## 11. What researchers need

The platform exists for its users. Bring these up without being asked.

- **Reproducible datasets.** A dataset version never changes after it was written, and it records where
  it came from: the input version, the code version, the config, the model versions, and the random
  seeds. This record is called **lineage**. With it, the question "which data was this model trained on?"
  has an answer.
- **Fast iteration.** A trial run on 1,000 sampled items that finishes in minutes and reports the
  estimated cost and time of the full run. A researcher finds mistakes before spending five days and a
  lot of money.
- **Visibility.** Progress per stage, items per second, counts of failures with their reasons, and the
  money spent so far.
- **Quality checks as a stage.** Check the format, look for duplicates, compare the spread of lengths and
  scores with the previous version, and fail the run when something has shifted a lot.
- **Self-service.** A researcher starts a run with a config file or a small library, without having to
  ask the platform team.

## 12. Pipelines that collect training attempts (reinforcement learning)

Some pipelines in this round do not process a fixed set of files. They collect data for **reinforcement
learning** (RL): training a model by letting it try tasks and rewarding the good results. The words:

- The **policy** is the model that is being trained.
- The **environment** is the place where it acts. For a coding task this is a **sandbox**, which is a
  small isolated machine, holding a code repository and a task such as "make the failing test pass".
- A **rollout** is one attempt at one task. The policy acts for many steps: it reads files, runs commands
  and edits code. Then it stops.
- The **verifier** is the program that judges the result. It runs the tests, or a checker, or a second
  model that acts as a judge.
- The **reward** is the number that the verifier gives, for example 1 for a pass and 0 for a fail.
  Training uses the rewards to improve the policy.

A rollout takes minutes, needs its own sandbox and many model calls, and can fail for reasons that have
nothing to do with the policy. That makes this pipeline harder than the one above. The points to know:

- **A broken environment is worse than a missing one.** A missing environment costs nothing. A broken
  one, where the tests can never pass, uses compute and then gives a reward that means nothing. So check
  every environment before it enters training.
- **Tell "the task failed" from "the infrastructure failed".** If the sandbox crashed or the network
  dropped, the policy did nothing wrong. Never record reward 0 for such a rollout. Run it again or drop
  it.
- **Staleness.** While rollouts run, training goes on and the policy changes. A rollout that ends ten
  minutes later was produced by an older policy than the one now being trained. That gap is called
  staleness. More rollouts in parallel give more data per hour and also more staleness. A scheduler has
  to balance the two.
- **Unreliable rewards.** Some tests fail now and then without a reason. Run the verifier more than once,
  or remove tasks whose known correct solution does not pass every time.
- **Reward hacking.** The policy finds a shortcut that earns the reward without doing the task, for
  example by editing the tests. So the verifier runs where the policy cannot reach it, on a clean copy of
  the tests.
- **Separate services.** Training, environments, model serving (called *inference*) and evaluation are
  separate services that scale and fail apart. When inference or the environments are down, the trainer
  should pause. It should not crash and lose the run.
- **Checkpoints at three levels.** This comes from a public report on RL infrastructure at large scale. A
  checkpoint is a saved state from which work can continue. The first level is the single rollout: a
  snapshot of its environment, so that a rollout that was interrupted can still be judged. The second
  level is the group of rollouts for one task, written to shared storage, so that a restart loads the
  finished groups. The third level is the training step: the weights of the model.
- **Sandboxes at that scale.** The same report gives numbers: one small virtual machine per rollout,
  hundreds of thousands of them in a cluster, and more than 500 started per second. The machines are
  *overcommitted*, which means that more sandboxes are placed on a machine than would fit if all of them
  used their full share at once. So each sandbox is placed by the CPU, memory and disk that are really in
  use at that moment. A sandbox can be copied with its files and memory, and it can be moved to another
  machine while it runs when its machine gets full.

## 13. A public example: a pipeline that builds environments

This is a real, published pipeline with the same shape as the round. Its goal: turn raw code repositories
into working training environments, with a model doing the work.

1. **Set the goal.** A model reads the repository and proposes 10 commands that should work when the
   setup is correct, each with a description of the output to expect.
2. **Set up.** A second model gets 3 of the 10 commands as its target. It installs and configures things
   until those commands run.
3. **Verify.** Run the 3 commands and compare their output with the descriptions.
4. **Repeat or discard.** If the output does not match, do step 2 again. After 5 tries, throw the
   environment away.

What it shows about design:

- There is a verification stage with a clear rule for passing.
- The number of retries has a limit.
- An input that keeps failing is discarded, not repaired forever.
- The main measure is **yield**: how many of the inputs become usable outputs.

## 14. Redraw from memory

Four things: the picture in section 7, the three layers of section 6 (manifest, atomic output, cache),
the table in section 9, and the order of reasoning in section 10.

Sentences to have ready:

- "I avoid redoing work in three layers: a manifest of shards, atomic output per shard, and a cache per
  item." (Sections 4 to 6)
- "Let me check which limit is reached first, because that one sets the real rate." (Section 8.1)
- "Adding workers does nothing here. The bottleneck is the quota, so I spend the design on the cache and
  the limiter." (Sections 8.5 and 10)
- "Each shard may run more than once, and every write is idempotent. That gives the effect of exactly
  once." (Section 9)
- "A failure of the infrastructure never becomes a reward of 0." (Section 12)
