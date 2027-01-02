Q: A pipeline died at 90%. What has to be redone?
A: The input is cut into pieces called shards. A table, the manifest, records for every stage and shard
whether it is DONE. Only the shards that are not DONE are run again. Inside those, the calls whose results
were already stored in the cache are not repeated.

Q: Name the three layers that keep a pipeline from redoing work.
A: One: a manifest, which is one row per stage and shard that says whether it is done. Two: atomic output,
where a shard's output is written to a temporary path and then renamed, so that it is whole or absent.
Three: a cache per item, where the result of each expensive call is stored under a key computed from its
inputs.

Q: What goes into the cache key for an expensive model call?
A: Everything that determines the answer: the text of the item, the model version, the prompt version and
the parameters. They are hashed into one short fingerprint. If any of them changes, the key changes, so
an old answer is never reused for a new question.

Q: Why write output to a temporary path and then rename it?
A: A worker can die in the middle of writing. With a rename at the end, the final path holds a complete
file or nothing, and never half a file. And because the final path is the same for every attempt, two
attempts cannot leave two different outputs.

Q: 10 million items of 1,500 tokens each. Limits: 3,000 requests per minute and 2 million tokens per minute. Which limit decides, and how long does the run take?
A: Work out each limit alone. Requests: 3,000 per minute is 50 per second, so 10 million items take
200,000 seconds, about 55 hours. Tokens: 15 billion tokens at 2 million per minute take 7,500 minutes,
which is 125 hours. The token limit decides. The real rate is 2 million ÷ 1,500 ≈ 1,333 calls per minute,
about 22 per second.

Q: 22 calls per second, and each call takes 2 seconds. How many calls are open at once?
A: Rate times duration: 22 × 2 = 44. The reason: the calls that started during the last 2 seconds are
still open.

Q: The quota of the external service is the limit. Do more workers help? What does?
A: No, because the machines are not what limits the rate. What helps is fewer or smaller calls: a cache,
removing duplicate inputs, a cheap filter in front of the expensive call, shorter prompts. The other
options are the service's cheaper offline batch mode and asking for more quota.

Q: Why do all workers share one rate limiter?
A: If each worker limited itself to the full allowed rate, twenty workers would send twenty times too
much. So one limiter holds the budget for all of them, and the workers fetch permits to send from it in
small batches.

Q: The service answers "too many requests" (status 429). What do you do?
A: Wait as long as the answer says in its Retry-After header, plus a random extra, so that the workers do
not all come back in the same instant. Then send more slowly. The refused call does not count as a failed
attempt of the item, because the item did nothing wrong.

Q: What is backpressure in a pipeline, and how do you get it?
A: A slow stage has to slow down the faster stage that feeds it. Otherwise the output of the fast stage
piles up until memory or disk is full. Put a queue with a maximum length between the stages. When it is
full, the fast stage has to wait.

Q: One item in a shard is bad. What happens?
A: Every item has its own status. The bad item is written to a separate output, the quarantine, together
with the reason, and the shard still completes. If the share of bad items passes a limit, for example
2%, the run stops, because something earlier in the pipeline is wrong.

Q: The researcher changes the score threshold. How long does the new run take?
A: Minutes. The scores are stored, so no model call is repeated. Applying the threshold is a separate,
cheap stage, and only that stage runs again.

Q: What makes a dataset version reproducible?
A: It never changes after it was written, and it records where it came from: the input version, the code
version, the config, the model versions and the random seeds. That record is called lineage.

Q: How does a change to one stage avoid a full rerun?
A: The key under which the output of a stage is stored is a hash of the stage's code version, its config
and the keys of its inputs. A change gives new keys to that stage and to every stage after it. The stages
before it keep their keys, so their stored results are found.

Q: What does a researcher run before a full run?
A: A trial on about 1,000 sampled items. It finishes in minutes, shows whether the output looks right,
and gives an estimate of the time and cost of the full run.

Q: What is a rollout?
A: One attempt at one task by the model that is being trained. The model acts for many steps in an
environment, for example an isolated machine with a code repository. Then a separate program, the
verifier, judges the result and gives a number, the reward.

Q: A rollout stopped because its sandbox crashed. What reward do you record?
A: None. The model did nothing wrong: the infrastructure failed. The rollout is run again or dropped.
Recording reward 0 would teach the model that what it did was bad.

Q: What is staleness in RL data collection, and what does it trade against?
A: Training continues while rollouts run. So a rollout that ends later was produced by an older version
of the model than the one that is being trained now. That gap is staleness. More rollouts in parallel
give more data per hour and also more staleness.

Q: Why is a broken environment worse than a missing one?
A: A missing environment costs nothing. A broken one, in which the task can never be solved, uses compute
and then gives a reward that means nothing. That teaches the model the wrong thing.

Q: Name the three levels of checkpoint in an RL run.
A: A checkpoint is a saved state from which work can continue. One: the single rollout, as a snapshot of
its environment, so that it can still be judged after an interruption. Two: the group of rollouts for
one prompt, so that a restart loads the finished groups. Three: the training step, which is the weights
of the model.

Q: How do you stop the model from cheating its way to the reward?
A: The model may find a shortcut, such as editing the tests so that they pass. So the verifier runs where
the model cannot reach it, on a clean copy of the result, with tests that are added only after the
attempt has ended.

Q: How do you find the bottleneck of a pipeline, and what follows from it?
A: Work out the rate of each stage. The slowest stage sets the speed of the whole pipeline, and that
stage is the bottleneck. Give the other stages only enough workers to keep up with it, because more
would be waste.

Q: A worker crashes after the model answered but before the score was stored. What happens?
A: That one call is made again and paid for twice. It cannot be avoided completely. Keep the loss small
by storing each score in the cache as soon as it arrives, not at the end of the shard. The second answer
goes under the same cache key, so there is still one score per example.

Q: The service answers "you are over your limit" or "we are overloaded". Why treat them differently?
A: "Over your limit" means our own rate is too high, so the limiter lowers its rate. "Overloaded" is not
caused by us: the worker waits longer after each failure, plus a random time, and these failures count
towards the circuit breaker. Neither counts against the example.

Q: Of 10,000 shards, 10 failed. What is the status of the run, and how is it answered cheaply?
A: The run reports both counts, and the researcher decides whether to try the 10 again or to accept the
dataset without them. If accepted, the lineage record says what is missing. The run keeps counters that
change when a shard finishes, so a status request does not read 10,000 rows.

Q: A week after a run, one raw file turns out to be broken. What do you redo?
A: Only the shards cut from that file, which the manifest records. Unchanged examples are found in the
cache, so only changed ones are paid for. The result is a new dataset version. The old one is never
changed, and the lineage shows which training jobs read it.

Q: Groups with a failed attempt are dropped. Why is that a danger for training?
A: Long, hard tasks run longer, so they fail more often for reasons that have nothing to do with the
model. Dropping them gives the trainer an easier mix of tasks than intended, and nobody sees it. So
every drop is recorded with its task and reason, and dropped tasks are tried again later.

Q: The model does something invalid during an attempt. Remove the attempt from the data?
A: No. An attempt that failed because of the infrastructure gets no reward and is made again. An attempt
where the model itself did something bad stays in the data with a low reward. If it were removed, the
model would never be told that the action was bad.
