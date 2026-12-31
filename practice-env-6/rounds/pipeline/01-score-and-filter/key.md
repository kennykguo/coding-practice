# Key: Score and filter

Diagram: [diagram.excalidraw](diagram.excalidraw). Open it after your attempt and compare it with your own drawing.

## Clarify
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

## Requirements
1. Throughput is bounded by the shared external quota: use all of it, never exceed it, share it fairly.
2. Never pay twice: a failure at 90% resumes, and unchanged work is reused across runs.
3. Researchers can iterate (sample runs, change the threshold for free) and reproduce any dataset.

## Estimates
- Requests: 5,000/min → 50M ÷ 5,000 = 10,000 min ≈ 7 days.
- Tokens: 50M × 1,500 = 7.5 × 10^10 ÷ 4M/min = 18,750 min ≈ **13 days**. Tokens bind.
- Real rate ≈ 2,667 requests/min ≈ 44/s. In flight = 44 × 3 s ≈ 130 calls. A few workers.
- So the design effort goes into reducing calls: dedupe (−20%), cheap pre-filter (maybe −50%), cache.
  50M → 20M calls ≈ 5 days.

## Design
```
config ─▶ CONTROL PLANE ─▶ run + manifest (stage, shard, state)
raw (immutable) ─▶ split ─▶ dedupe ─▶ cheap filter ─▶ SCORE (external) ─▶ threshold ─▶ merge ─▶ dataset vN
                                                        │      ▲
                                             shared RATE LIMITER   SCORE CACHE: hash(example, model, prompt version)
```
- Shards of ~1,000 examples. Manifest row per (stage, shard). Stage output written to a temporary path,
  then renamed.
- **Store the score, not the decision.** The threshold is a separate cheap stage, so changing it costs nothing.
- Score cache is per example and is written as each response arrives.
- Limiter: central token bucket in requests and in tokens. Workers lease budget in small batches. Per
  researcher shares, plus a reserved slice for sample runs.
- Sample run: 1,000 random examples, gives the score distribution and a cost and time estimate.
- Lineage record per dataset version: raw version, code commit, prompt version, model version, threshold.

## One request end to end
1. Researcher submits a config. Control plane creates the run and 50,000 shard rows per stage.
2. Dedupe and cheap filter run on CPU workers. They are fast.
3. A score worker claims a shard, looks up each example in the cache, and for the misses asks the limiter
   for budget (estimated tokens), then calls the API.
4. Each response is validated and written to the cache. When all 1,000 are in: write the shard output,
   rename, mark DONE.
5. Threshold stage, merge, publish `dataset v7` with its lineage.

## Failure drill
- Worker dies at example 600 of a shard → the shard is retried. 600 cache hits, 400 calls.
- The whole pipeline crashes at 90% → restart reads the manifest and runs only shards that are not DONE.
- 429 from the API → obey Retry-After, back off with jitter, lower the bucket rate. Do not count it as an
  attempt of the item.
- API down for an hour → circuit breaker opens, the run pauses, the queue stays.
- An example is refused or too long → per-item status, goes to a quarantine file with the reason. The
  shard still completes. If more than 2% are quarantined, stop the run.
- The researcher changes the prompt → new prompt version, new cache keys for the score stage only. Dedupe
  and filter output are reused.
- The provider changes the model behind the same name → pin the model version. It is part of the cache key.
- Two researchers run at once → the limiter divides the budget. Neither exceeds the company quota.

## Curveballs
- [14] How long does the full run take? Show me the arithmetic.
- [20] So what do more workers buy you?
- [25] It died at 90 percent. Exactly what gets redone?
- [30] The researcher wants a threshold of 0.8 instead of 0.7. How long does that take?
- [35] Thirty researchers, one quota. Somebody starts a 50-million run on Friday night.
- [39] How does a researcher prove, six months later, which data trained a model?

## Rubric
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
