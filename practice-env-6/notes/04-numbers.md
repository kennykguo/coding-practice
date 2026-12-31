# Numbers and estimates

Read this page from top to bottom. Sections 1 to 3 give the tools. Sections 4 to 6 are three worked
examples, each written out one calculation at a time. Section 8 lists what to redo from memory.

## 1. Why estimate at all

Early in a design round, a rough number tells you where the hard part of the problem is. Without one, you
may spend twenty minutes on a part that does not matter.

An example. Someone asks for a pipeline that sends 10 million examples to a model service. The natural
first thought is "I need a lot of workers". Section 4 shows with four lines of arithmetic that about 44
calls are open at any moment. A handful of workers is enough, and the real problem is the quota of the
service. That changes the whole design.

Three rules for doing it in an interview:

- Two or three numbers early in the round are enough.
- Round hard. A day has 86,400 seconds. Use 100,000. The answer only has to be right to within a factor
  of about 2.
- Say the method aloud, not only the result. The interviewer judges how you got there.

A note on writing large numbers: `10^5` means a 1 followed by 5 zeros, so 100,000. Likewise `10^7` is
10 million and `10^9` is 1 billion. To multiply two such numbers, add the small numbers: `10^7 × 10^3 =
10^10`. To divide, subtract them: `10^7 ÷ 10^5 = 10^2 = 100`.

## 2. Facts to know by heart

Units of time first: a millisecond (ms) is a thousandth of a second. A microsecond (µs) is a millionth. A
nanosecond (ns) is a billionth.

**Converting "per day" into "per second".** A day has about 10^5 seconds. So divide the daily count by
100,000.

| Per day | Per second |
|---|---|
| 1 million | about 12 |
| 100 million | about 1,200 |
| 1 billion | about 12,000 |

(The exact divisor is 86,400, which is why the answers are 12 and not 10.) A week has 168 hours.

**How long things take.**

| Operation | Time | What it tells you |
|---|---|---|
| Read from memory | about 100 ns | Practically free |
| Read from an SSD at a random position | about 100 µs | 1,000 times slower than memory |
| One message to another machine in the same datacenter, and its answer | about 0.5 ms | A network call costs more than a disk read |
| The same across a continent | 50 to 150 ms | Keep parts that talk often in one place |
| Write one row to a database | about 1 ms | One database machine handles a few thousand writes per second |
| Write one file to an object store | 10 to 100 ms | Slow per file, but very many files can be written in parallel |
| One call to a large model | 1 to 30 s | By far the slowest step in most pipelines |

## 3. Three formulas

Each formula comes with the reason why it holds. If you know the reason, you can rebuild the formula in
the round.

**Formula 1: total time = number of items ÷ rate of the slowest stage.**

Work flows through several stages. Whatever the other stages do, items leave the system only as fast as
the slowest stage lets them through. That stage is called the **bottleneck**. Example: 1 million items,
and the slowest stage handles 50 per second. 1,000,000 ÷ 50 = 20,000 seconds, which is about 5.5 hours.

**Formula 2: number in progress at once = rate × duration.**

Suppose 50 requests start every second and each one takes 2 seconds. Look at the system at any moment.
The requests that started during the last 2 seconds are still open, and that is 50 × 2 = 100 requests.
So 100 are in progress at once. The name of this rule is *Little's law*.

It answers every question of the form "how many do I need at the same time?": threads, connections,
sandboxes, running jobs.

**Formula 3: workers = number in progress ÷ slots per worker, plus spare capacity.**

A **slot** is one place on a worker where one job can run. If 1,400 jobs are in progress and one worker
has 4 slots, you need 1,400 ÷ 4 = 350 workers. Add about 30% on top, so that a busy hour or a few dead
machines do not cause a queue: 350 × 1.3 ≈ 450.

## 4. Worked example 1: a pipeline that calls a model service

**Given.** 10 million examples. One call to the service per example. One call takes 2 seconds and uses
1,500 tokens, counting the text sent and the text returned. (A **token** is a piece of text, roughly three
quarters of a word. Model services count and limit by tokens.) The service has two limits: 3,000 requests
per minute and 2 million tokens per minute.

**Question 1: how long does the run take?** There are two limits, so work out the time under each one
alone.

- Under the request limit: 3,000 per minute is 50 per second. 10,000,000 ÷ 50 = 200,000 seconds. Divide
  by 3,600 to get hours: about **55 hours**.
- Under the token limit: the run needs 10,000,000 × 1,500 = 15 billion tokens. At 2 million per minute
  that is 15,000,000,000 ÷ 2,000,000 = 7,500 minutes. Divide by 60: **125 hours**.

Both limits apply at the same time, so the run cannot be faster than the slower of the two. The answer is
125 hours. People say that the token limit **binds**: it is the one you actually run into.

**Question 2: what is the real rate?** The token limit allows 2,000,000 ÷ 1,500 ≈ 1,333 calls per minute.
That is about **22 calls per second**, less than half of what the request limit would allow.

**Question 3: how many workers?** Use formula 2. 22 calls per second × 2 seconds per call = **44 calls
open at once**. One worker can hold many open calls, so a handful of workers is enough.

**What this means for the design.** Adding workers changes nothing, because the machines are not the
limit. The only ways to finish sooner are ways to make fewer or smaller calls, or to get more quota: a
cache of results, removing duplicate inputs, a cheap filter before the expensive call, shorter prompts,
the service's offline batch mode, or a higher quota.

**Putting a number on that.** Suppose 30% of the inputs are duplicates, and a cheap filter removes half
of what is left. Then 10 million × 0.7 × 0.5 = 3.5 million calls remain. The time shrinks in the same
proportion: 125 hours × 0.35 ≈ **44 hours**.

## 5. Worked example 2: a job system

**Given.** 100,000 jobs per day. A job runs for 20 minutes on average. While a job runs, its worker sends
a **heartbeat** every 10 seconds. A heartbeat is a small "still alive" message, and each one causes one
write to the database. `02-job-execution.md` explains why it is needed.

**How many jobs arrive per second?** 100,000 per day ÷ 86,400 seconds ≈ **1.2 per second**. The busiest
hour may be 10 times higher.

**How many jobs run at the same time?** Use formula 2. 20 minutes is 1,200 seconds. 1.2 per second × 1,200
seconds ≈ **1,400 jobs**.

**How many workers?** Use formula 3 with 4 slots per worker. 1,400 ÷ 4 = 350, and 30% on top gives about
**450 workers**.

**How many database writes come from heartbeats?** Each of the 1,400 running jobs writes once per 10
seconds: 1,400 ÷ 10 = **140 writes per second**. One database machine handles a few thousand, so this is
fine.

**What if the load is 100 times higher?** Then it is 14,000 heartbeat writes per second, more than one
database machine handles. So when the interviewer asks "what breaks first as this grows?", the answer is
the heartbeat writes, and the first fix is to keep heartbeats out of the database.

**How much storage?** One row per job, about 2 KB each. 100,000 rows × 2 KB = 200 MB per day. Times 365
days: about **73 GB per year**. That is small. The logs of the jobs are much larger, so they go into an
object store and not into the database.

## 6. Worked example 3: collecting attempts for training

Some words first. `03-data-pipeline.md`, section 12, explains them in full. A **rollout** is one attempt
by a model at one task. Each rollout runs in its own **sandbox**, a small isolated machine. During a
rollout the model takes many **steps**, and each step is one call to the service that runs the model.
That service is called the *inference* service.

**Given.** 1 million tasks. 8 rollouts per task. A rollout takes 10 minutes and has 30 steps.

**How much sandbox time in total?** 1 million × 8 = 8 million rollouts. Each takes 600 seconds.
8,000,000 × 600 = 4.8 billion seconds of sandbox time.

**How long with 50,000 sandboxes running at once?** 4,800,000,000 ÷ 50,000 = 96,000 seconds. That is
about **27 hours**.

**How many sandboxes must be started per second?** All 50,000 sandboxes are replaced every 600 seconds,
because each rollout gets a fresh one. 50,000 ÷ 600 ≈ **83 starts per second**.

**How many model calls per second?** 30 steps in 600 seconds is one step every 20 seconds per rollout.
With 50,000 rollouts in progress: 50,000 ÷ 20 = **2,500 calls per second** to the inference service.

**What this means for the design.** 2,500 model calls per second is a much heavier load than 83 sandbox
starts per second. So the likely bottleneck is the inference service, not the sandboxes.

## 7. How to say it in the round

Say the comparison, then the result, then what it means for the design. For example 1 it sounds like
this:

> "Let me check which limit binds. By requests the run takes 55 hours, by tokens 125 hours. So tokens
> bind, and the real rate is about 22 calls per second. That means about 44 calls open at once. So workers
> are not the bottleneck, and I should spend the design on the cache and the limiter."

The pattern is always the same: a number, then "so", then a decision.

## 8. Redo from memory

- The two tables in section 2.
- The three formulas in section 3, each with its reason.
- Example 1 from the given numbers to "44 calls open at once", without looking.
