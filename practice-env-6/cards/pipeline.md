Q: The pipeline died at 90%. What is redone?
A: Only shards not marked DONE in the manifest. Inside those, items already in the per-item cache are free.

Q: Three layers of "do not redo work".
A: A run manifest per stage and shard. Atomic stage output (temporary path, then rename). A
content-addressed cache per item.

Q: What is the cache key for an expensive model call?
A: Hash of the item content, the model version, the prompt version and the parameters.

Q: Why write to a temporary path and rename?
A: So a half-written output is never visible, and two attempts cannot both produce a final file.

Q: 10 million items, limit 3,000 requests/min and 2 million tokens/min, 1,500 tokens each. Which binds?
A: Tokens: 2M ÷ 1,500 ≈ 1,333 requests/min, below 3,000. About 22/s, 125 hours.

Q: How many calls in flight at 22 per second and 2 seconds each?
A: Rate × latency = 44.

Q: The external quota binds. Do more workers help? What does?
A: No. Cache, deduplicate inputs, a cheap filter before the costly call, shorter prompts, batch endpoint,
more quota.

Q: Why one shared rate limiter?
A: Otherwise every worker believes it owns the whole quota. A central token bucket hands out small leases
of budget.

Q: What do you do on a 429?
A: Obey Retry-After, back off with jitter, lower the send rate. It does not count as an attempt of the item.

Q: What is backpressure in a pipeline?
A: Bounded queues between stages. A slow stage makes the stage before it block, and memory does not fill.

Q: One item in a shard is bad. What happens?
A: Per-item status. It goes to quarantine with a reason and the shard completes. If the bad fraction
passes a limit, stop the run.

Q: The researcher changes the threshold. How long?
A: Minutes: scores are stored, and the threshold is its own cheap stage.

Q: What makes a dataset version reproducible?
A: It is immutable and records its lineage: input snapshot, code commit, config, model versions, seeds.

Q: How does changing one stage avoid a full rerun?
A: Output keys are a hash of code version, config and input keys. Only the changed stage and later ones
have new keys. Earlier ones are cache hits.

Q: What does a researcher run before a full run?
A: A sample run of about 1,000 items: results in minutes, plus a time and cost estimate.

Q: What is a rollout?
A: One attempt at a task: the policy acts in an environment for many steps, then a verifier gives a reward.

Q: An attempt died because the sandbox died. What reward?
A: None. It is an infrastructure failure and is retried. It must never be recorded as reward zero.

Q: What is staleness in RL data collection, and what does it trade against?
A: Samples come from older weights than the ones being trained. More parallel collection gives more
throughput and more staleness.

Q: Why is a broken environment worse than a missing one?
A: It uses compute and gives a reward that means nothing, which teaches the wrong thing.

Q: Three levels of checkpoint in an RL run.
A: The rollout (environment snapshot), the group of rollouts for one prompt, the training step (weights).

Q: How do you stop the agent from cheating the reward?
A: The verifier runs outside the agent's reach, on a clean copy, with tests added after the attempt.

Q: How do you find the bottleneck of a pipeline?
A: Rate per stage. The slowest stage sets the total. Size the other stages to match it and no more.
