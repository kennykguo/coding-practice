# Key: Score and filter

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

This key is a model answer, written in the order of the 45 minutes. Every design decision comes after the
problem that forces it, so you can follow the reasoning without knowing the answer in advance.
`notes/03-data-pipeline.md` builds the same ideas more slowly. The section numbers in brackets point there.

## Clarify

The mock tool reads this list, so its format is fixed. Each line is: words that may appear in your
question | what the interviewer answers.

- scale, how many, size, volume | 50 million examples, about 1,500 tokens each. New data arrives weekly.
- limit, rate, quota, api, external | 5,000 requests per minute and 4 million tokens per minute, shared by everyone in the company. Calls take about 3 seconds.
- cost, money, budget | Each call costs money. Paying twice for the same example is the thing they hate most.
- researcher, user, who, how many | About 30 researchers. Each wants their own scoring prompt and threshold.
- how fast, deadline, latency, turnaround | A full run in a few days is fine. A test on a sample should take minutes.
- output, result, format, score | A dataset with the kept examples, the scores, and a way to know exactly how it was made.
- duplicate, dedupe, same | Yes, maybe 20 percent of the raw examples are near-copies.
- fail, bad, error, refuse | Some examples are too long or get refused by the model.
- batch, offline, async api | The provider has a batch mode: half the price, results within 24 hours.
- change, prompt, iterate, version | They change the scoring prompt often. They change the threshold even more often.

## Step 1 (minutes 0 to 5): from the answers to the requirements

The prompt says only this: researchers have a pile of raw examples, a large model behind an external
service decides which ones are good, and they want a platform that builds the filtered datasets. It says
nothing about size, speed, cost or limits. So the first task is to ask.

Two words first. A **token** is a piece of text, roughly three quarters of a word. Model services count,
limit and bill by tokens. A **quota** is the amount of use that a service allows in a period of time.

Every answer in the list above changes the design. This table shows how:

| What you learn | What the design therefore needs |
|---|---|
| 50 million examples of about 1,500 tokens each | Work in parallel, and a calculation of how long a run takes |
| The service allows 5,000 requests per minute and 4 million tokens per minute, for the whole company | One place that counts what all workers send, so that the total stays under both limits |
| Every call costs money, and paying twice is what they hate most | A stored result for every call, so that the same question about the same example is never sent twice |
| 30 researchers, each with their own scoring prompt and threshold | Results kept apart per prompt, and a fair division of the quota |
| The threshold changes even more often than the prompt | A new threshold must not cause a single call to the model |
| A full run may take a few days, a test must take minutes | A small trial run on a sample |
| They want to know exactly how a dataset was made | A record, stored with each dataset, of every input and version that produced it |
| About 20% of the raw examples are near-copies | Copies removed before the expensive step |
| Some examples are too long or are refused by the model | A way to set single bad examples aside without stopping the run |
| A batch mode at half the price, with results within 24 hours | A cheaper path for runs that are not urgent |

Now reduce the table to three requirements and say them aloud:

1. The speed of a run is set by the shared quota. Use all of it, never exceed it, and share it fairly.
2. Never pay twice. A run that fails at 90% continues from there, and work that has not changed is reused
   in later runs.
3. Researchers can try things quickly (a trial on a sample, a new threshold at no cost), and they can
   reproduce any dataset later.

Then say what you leave out: running the scoring model yourself, scoring single examples in real time,
and judging whether a researcher's prompt is a good one. These are called **non-goals**. Saying them takes
ten seconds, and it shows that you chose the scope on purpose.

## Step 2 (minutes 5 to 10): how long does a run take?

**Why calculate anything?** To find out which part of the system limits the speed. The method is in
`notes/04-numbers.md`, section 4. There are two limits, so work out the time under each one alone.

**Under the request limit alone.** 50,000,000 examples ÷ 5,000 requests per minute = 10,000 minutes.
Divide by 60 to get hours: 167 hours. That is about 7 days.

**Under the token limit alone.** The run needs 50,000,000 × 1,500 = 75 billion tokens. At 4 million tokens
per minute that is 75,000,000,000 ÷ 4,000,000 = 18,750 minutes. That is 312 hours, about **13 days**.

**Which one counts?** Both limits apply at the same time, so the run cannot be faster than the slower of
the two. The answer is 13 days. People say that the token limit **binds**: it is the one you run into.

**What is the real rate?** The token limit allows 4,000,000 ÷ 1,500 ≈ 2,667 calls per minute. That is
about 44 calls per second.

**How many calls are open at the same time?** Use the rule "number in progress = rate × duration". One
call takes 3 seconds. 44 per second × 3 seconds ≈ 130 open calls. One worker can hold many open calls, so
a few workers are enough.

**What the numbers tell you.** There are two conclusions, and both shape the design.

- The machines are not the limit. With more workers the run still takes 13 days, because the quota
  decides the speed.
- 13 days is longer than "a few days". So the only way to be faster is to make fewer calls. Suppose
  removing copies saves 20%, which leaves 40 million examples. Suppose a cheap filter then removes half of
  those, which leaves 20 million. 20,000,000 × 1,500 = 30 billion tokens, and 30,000,000,000 ÷ 4,000,000 =
  7,500 minutes. That is about 5 days.

One more thing to say aloud: these times assume that the run gets the whole quota. The quota is shared by
the company, so a run that gets half of it takes twice as long.

## Step 3 (minutes 10 to 20): the design, one problem at a time

Start from the simplest thing that could work. One script reads the 50 million examples one after the
other. For each example it calls the model with the researcher's prompt and gets a score back. If the
score is above the threshold, it appends the example to an output file. Now go through what breaks. Each
time, add one part.

**3.1 One call after the other is far too slow.** 50 million calls of 3 seconds each take 150 million
seconds, which is more than four years. So the input is cut into pieces that many machines process at the
same time. A piece is called a **shard**. With about 1,000 examples per shard there are 50,000 shards. The
machines are called **workers**. One processing step of the pipeline is called a **stage**. A worker takes
one shard, runs one stage on it, and writes the output of that shard. When something fails, one shard is
run again, and not the whole input. [Section 3]

**3.2 After a crash, nobody knows which shards are finished.** So the state of every shard is written
down. One execution of the pipeline, on one input with one set of settings, is called a **run**. When a
run starts, a service called the **control plane** writes a table with one row per stage and shard. Each
row holds a state (PENDING, RUNNING, DONE or FAILED) and the path of the output. This table is the **run
manifest**. To continue after a crash, the system runs every row that is not DONE. [Section 4]

A worker takes a shard by marking its row with a single write that only one worker can win. The mark runs
out after a short time unless the worker keeps reporting that it is alive. If the worker dies, the mark
runs out, and another worker takes the shard. `notes/02-job-execution.md`, sections 4 and 5, explains this
in full.

**3.3 A worker can die while it writes the output of a shard.** Half a file would sit at the output path,
and the next stage would read it as if it were complete. So the worker writes to a temporary path first.
When the file is complete, the worker renames it to the final path and then marks the row DONE. A rename
happens completely or not at all. Something with that property is called **atomic**. The final path is
built only from the run, the stage and the shard. So two attempts at the same shard aim at the same path
and cannot leave two different outputs. [Section 5]

**3.4 A shard that is run again would pay again for calls that already succeeded.** A worker dies at
example 600 of a shard. The shard is run again, and without further help the first 600 calls are paid for
twice. So the answer to every call is stored, under a key that is computed from everything that
determines the answer:

```
key = hash(text of the example, model version, prompt version)
```

A **hash** is a function that turns any data into a short fingerprint of fixed length. The same data
always gives the same fingerprint. Before each call, the worker computes the key and looks it up. If a
score is stored under that key, the worker uses it and makes no call. If not, it makes the call and
stores the score at once, and not at the end of the shard. A store like this is called a
**content-addressed cache**, because the place of an entry is computed from its content. [Section 6]

Why the two versions are part of the key: a score from an older prompt or an older model answers a
different question, so it must not be found. And because the key does not contain the run or the
researcher, a later run with the same prompt finds every score that an earlier run paid for.

**3.5 The threshold changes more often than anything else.** Suppose the pipeline stored only "kept" or
"dropped" for each example. Then a researcher who wants a threshold of 0.8 in place of 0.7 would need
every answer again. So the scoring stage stores the score itself for every example. A separate stage after
it reads the scores and keeps the examples above the threshold. That stage makes no call to the model. The
rule to say aloud: "I store the score, not the decision."

**3.6 The run takes 13 days, and every call costs money.** The only way to improve both is to make fewer
calls. So two cheap stages run before the scoring stage:

- The **dedupe** stage removes copies. It computes a fingerprint of each example's text after small
  differences are removed (upper and lower case, extra spaces), and it keeps one example per fingerprint.
  The answers said that about 20% of the examples are near-copies.
- The **cheap filter** removes examples that are clearly bad without asking the large model: too short,
  wrong language, broken text. This is done with simple rules or with a small model that we run
  ourselves. Step 2 assumed that it removes about half.

Both stages need only ordinary CPU machines and are fast.

**3.7 Many workers share one quota with two limits.** A single worker cannot know what the other workers
send. If each of them sends as fast as it can, the total goes over the limit and the service refuses
requests. So all workers ask one shared service before they send. This service is the **rate limiter**.

The usual way to build it is called a *token bucket*. Picture a bucket that is refilled at the allowed
rate. A sender must take something out of the bucket before it sends, and it waits when the bucket is
empty. So the total can never be faster than the refill. Here there are two buckets, because there are two
limits. One is refilled with 5,000 requests per minute. The other is refilled with 4 million model tokens
per minute. Before a call, the worker takes 1 from the first bucket and the estimated number of tokens of
that call from the second. (The word "token" in the name of the algorithm only means "permit". It is a
coincidence that one of our buckets counts model tokens.)

Two details make it work in practice:

- A worker does not ask the limiter before every single call. It takes a small amount of budget in
  advance, for example enough for its next 100 calls, and comes back when that is used up. This keeps the
  number of network calls to the limiter low.
- The limiter must adapt. The quota belongs to the whole company, so other systems use it too, and our
  limiter cannot see them. When the service answers with HTTP status 429, which means "too many requests",
  the worker waits as long as the `Retry-After` header of that answer says, plus a small random extra
  time. The limiter then lowers its refill rate, for example to half, and raises it again in small steps
  while all goes well. [Section 8]

**3.8 Thirty researchers share this limiter.** Without a rule, one researcher's run of 50 million examples
would take the whole quota for days. So the limiter gives every researcher a share. A share that its owner
does not use goes to the others, so that the whole quota is still used. A small slice is kept in reserve
for trial runs.

**3.9 A researcher should not find out after five days that the prompt was bad.** So there is a **sample
run**: the same pipeline on 1,000 randomly chosen examples. It takes minutes. It reports how the scores
are spread, which helps the researcher to choose a threshold, and it estimates the cost and the time of
the full run. It uses the reserved slice of the quota, so it never waits behind a large run.

**3.10 Six months later, somebody asks how a dataset was made.** So two things are fixed. The raw input
is stored under a version and is never changed afterwards. And the output is a **dataset version**, which
is also never changed, stored together with a record of where it came from: the raw version, the version
of the pipeline code, the prompt version, the model version and the threshold. This record is called
**lineage**. With the same five values, the pipeline produces the same dataset again. [Section 11]

**3.11 Some runs can wait, and the batch mode costs half.** The scoring stage can send the examples that
are not in the cache through the provider's batch mode. The results come back within 24 hours and go into
the same cache. A researcher chooses this per run. The trade is money against waiting time.

**The picture.** These are the parts from above.

```
config ─▶ CONTROL PLANE ─▶ run + manifest (one row per stage and shard)

raw input ─▶ split into ─▶ dedupe ─▶ cheap ─▶ SCORE ─▶ threshold ─▶ merge ─▶ dataset version N
(versioned)  shards                  filter     │                            + lineage
                                                ├── SCORE CACHE: key = hash(example, model version, prompt version)
                                                └── RATE LIMITER (shared, two buckets) ──▶ external model service
```

**The calls of the platform.** There are four, and each one comes from an answer in step 1.

| Call | Why it exists |
|---|---|
| `sample_run(config)` | A test on 1,000 examples must take minutes |
| `submit_run(config) → run_id` | Starts a full run. The config names the raw version, the prompt version, the model version, the threshold, and whether to use the batch mode |
| `status(run_id)` | Progress per stage, the number of failed examples with their reasons, and the money spent so far |
| `dataset(name, version)` | Returns the kept examples with their scores, and the lineage record |

**What is stored.** Each record was introduced by one of the problems above.

| Record | Fields | Purpose |
|---|---|---|
| Manifest row | run, stage, shard, state, attempt, owner, output path | Which shards are done, and who works on the others (3.2) |
| Cache entry | key, score, or the reason why the example could not be scored | No call is paid for twice (3.4) |
| Dataset version | name, version, raw version, code version, prompt version, model version, threshold | How the dataset was made (3.10) |

## One request end to end

Trace one run through every part. Interviewers ask for this, and it is the fastest way to find a hole in
your own design.

1. **Submit.** A researcher submits a config. The control plane creates the run and writes the manifest:
   50,000 rows for each stage, all PENDING.
2. **Cheap stages.** CPU workers take shards for the dedupe stage and then for the cheap filter. Each
   shard's output is written to a temporary path, renamed, and its row is marked DONE. These stages are
   fast.
3. **Score.** A scoring worker takes a shard. For each example it computes the cache key and looks it up.
   For the examples that are not in the cache, it asks the limiter for budget, giving the estimated number
   of tokens, and then calls the service.
4. **Store.** Each answer is checked: is it a score in the expected form? Then it is written to the cache
   at once. When all examples of the shard have a score, the worker writes the output of the shard to a
   temporary path, renames it, and marks the row DONE.
5. **Publish.** The threshold stage keeps the examples above the threshold. The merge step writes the
   result as a new dataset version, for example version 7, together with its lineage.

## Failure drill

Go through the parts one by one and let each of them fail. For each failure say three things: what is
observed, what the system does, and why the result is still correct.

**A worker dies at example 600 of a shard.** Its mark on the manifest row runs out, and another worker
takes the shard. That worker finds the first 600 scores in the cache and makes 400 calls. Nothing was paid
for twice.

**The whole pipeline crashes at 90%.** After the restart, the control plane reads the manifest and runs
only the shards that are not DONE. Inside those shards, the cache holds every score that had already
arrived.

**The service answers 429.** The worker waits as long as `Retry-After` says, plus a small random time.
The limiter lowers its refill rate. The 429 does not count as a failed attempt of that example, because
nothing is wrong with the example.

**The service is down for an hour.** If every example simply retried, each one would use up its attempts
and be marked as failed, although nothing is wrong with it. So after many failures in a row, the workers
stop sending completely and the run is paused. This is called a **circuit breaker**. The shards stay
PENDING in the manifest. One test request is sent now and then, and when it succeeds the run continues.
The stages before scoring are not a problem during the pause: their output is stored as shard files and
waits there. If stages passed examples to each other in memory, the queue between them would need a
maximum length, so that a fast stage has to wait for a slow one. That waiting is called **backpressure**.

**An example is too long, or the model refuses it.** The example gets a status of its own with the
reason, and it goes to a separate output file called the **quarantine**. The shard still completes,
because one bad example must not block 999 good ones. If more than 2% of the examples end up in the
quarantine, the run stops: that many failures mean that something before this stage is wrong, and going
on would waste money.

**The researcher changes the prompt.** The prompt gets a new version. The prompt version is part of the
cache key, so the scoring stage finds nothing and pays for new scores. That is correct, because the old
scores answer the old prompt. The outputs of the dedupe stage and of the cheap filter do not depend on
the prompt, so they are reused.

**The provider changes the model behind the same name.** Scores from before and after the change would
be mixed, and nobody could reproduce the dataset. So the config names an exact model version, not just a
model name, and that version is part of the cache key.

**Two researchers run at the same time.** The limiter divides the budget between them by their shares.
Together they stay under the company's quota, and neither one stops the other.

## Curveballs

The mock tool asks these during the round. The number in brackets is the minute. Model answers follow in
the next section.

- [14] How long does the full run take? Show me the arithmetic.
- [20] So what do more workers buy you?
- [25] It died at 90 percent. Exactly what gets redone?
- [30] The researcher wants a threshold of 0.8 instead of 0.7. How long does that take?
- [35] Thirty researchers, one quota. Somebody starts a 50-million run on Friday night.
- [39] How does a researcher prove, six months later, which data trained a model?

## Answers to the curveballs

**"How long does the full run take? Show me the arithmetic."** Say step 2 aloud. By requests alone it is
about 7 days. By tokens alone it is 75 billion tokens ÷ 4 million per minute = 18,750 minutes, about 13
days. Both limits apply, so the answer is 13 days, and the token limit is the one that binds. With the
copies removed and a cheap filter in front, about 20 million calls remain, which is about 5 days.

**"So what do more workers buy you?"** Nothing, once there are enough of them to hold about 130 open
calls. The allowed rate is 44 calls per second, and one call takes 3 seconds, so 44 × 3 ≈ 130 calls are
open at any moment. A few workers can do that. Everything beyond it would only wait for the limiter. So I
spend the design on making fewer calls: the cache, the dedupe stage and the cheap filter.

**"It died at 90 percent. Exactly what gets redone?"** Two levels. The manifest says which shards are not
DONE, and only those are run again. Inside each of those shards, every score that had arrived is in the
cache, so only the examples without a score are sent to the service. Nothing that was paid for is paid
for again.

**"The researcher wants a threshold of 0.8 instead of 0.7. How long does that take?"** Minutes, and it
costs nothing. The scoring stage stored the score of every example, not the decision. So only the
threshold stage and the merge run again, on CPU machines, without a single call to the model. The result
is a new dataset version whose lineage differs only in the threshold. (See 3.5.)

**"Thirty researchers, one quota. Somebody starts a 50-million run on Friday night."** The limiter gives
every researcher a share of the quota, and a slice is reserved for sample runs. On Friday night nobody
else is running, so the big run gets the unused shares and uses the whole quota. On Monday morning the
others take their shares back, and the big run slows down without failing. A sample run still takes
minutes. I would also offer the batch mode for this run, because it is not urgent and costs half. (See 3.8
and 3.11.)

**"How does a researcher prove, six months later, which data trained a model?"** Through two links. The
training job records the name and version of the dataset that it read. That dataset version was never
changed, and its lineage record names the raw version, the code version, the prompt version, the model
version and the threshold. With those five values the same dataset can be built again and compared.
(See 3.10.)

## More follow-ups to answer aloud

Candidates report these follow-ups for pipelines that call a model service. The mock tool does not ask
them. Answer each one aloud in about two minutes, then compare.

**"A worker crashes after the model answered, but before the score was stored."** That one call is made
again and paid for twice. It cannot be avoided completely. The damage is kept small by storing each score
in the cache as soon as it arrives, not at the end of the shard. The second answer is stored under the
same cache key, so there is still one score per example. (See 3.4.)

**"The service sometimes answers 'you are over your limit' and sometimes 'we are overloaded'. Do you
treat them the same?"** No. "Over your limit" means that our own rate is too high, so the limiter lowers
its rate. "Overloaded" is not caused by us, so lowering our rate does not fix it: the worker waits longer
after each failure, plus a random time, and these failures count towards the circuit breaker. Neither one
counts as a failure of the example, because nothing is wrong with the example.

**"10,000 shards: 9,990 succeeded and 10 failed. What is the status of the run?"** Not simply "failed",
and not simply "done". The run reports both counts, and the researcher decides: try the 10 again, or
accept the dataset without them. If they accept, the lineage record says how many examples are missing
and why. The status must be cheap to ask for. So the run keeps counters that change when a shard
finishes, and a status request reads the counters, not 10,000 rows.

**"A week later, somebody finds that one raw file was broken. What do you redo?"** Add one field to the
manifest row: the raw files that the shard was cut from. Then the affected shards can be listed. A new run
with the repaired file runs only those shards. Examples that did not change are found in the cache, and
only the changed ones are paid for. The result is a new dataset version. The old version is never
changed, and the lineage shows which training jobs read it, so those people can be told. (See 3.10.)

**"Two people start the same run at the same moment."** Make the run id a hash of the config.
Then the second submit finds that the run exists and gets the same run id back. Inside a run, a shard is taken by one
worker through a write that only one can win. And every output is written under a temporary name and
then renamed, so two writers can never leave a mixed file.

## Rubric

After the round, the mock tool asks you about these one by one. Answer yes only for what you said aloud
or drew.

- Stated 2 or 3 key requirements early
- Computed both limits and found that tokens bind
- Said that workers are not the bottleneck, and moved the effort to reducing calls
- Shards as the unit of retry, with a manifest
- Atomic stage output (temporary path, then rename)
- Per-example cache keyed by content and versions
- Stored scores and made the threshold a separate stage
- One shared limiter in both units, adaptive on 429
- Backpressure or a paused run when the API is down
- Per-item failures and a quarantine with a stop limit
- Sample run before the full run
- Dataset versions with lineage
- Asked before assuming, and took the nudges
