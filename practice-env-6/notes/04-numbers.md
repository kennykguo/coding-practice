# Numbers and estimates

Two or three numbers early in the round are enough. Round hard. Say the method, not only the result.

## To know by heart

| Fact | Value |
|---|---|
| Seconds in a day | 86,400 ≈ 10^5 |
| 1 million per day | ≈ 12 per second |
| 1 billion per day | ≈ 12,000 per second |
| Hours in a week | 168 |
| Memory read | ~100 ns |
| SSD random read | ~100 µs |
| Network round trip in one datacenter | ~0.5 ms |
| Round trip across a continent | ~50 to 150 ms |
| One call to a large model | ~1 to 30 s |
| One database row write, one node | ~1 ms; a single node handles a few thousand writes/s |
| Object store write | ~10 to 100 ms, very high total throughput |

## Three formulas

- **Total time** = items ÷ rate of the bottleneck.
- **In flight** = rate × latency (Little's law). This gives threads, connections, sandboxes needed.
- **Workers** = arrival rate × mean run time ÷ slots per worker, plus headroom (30%).

## Worked example 1: external model API

10 million examples. One call per example, 2 s, 1,500 tokens in and out.
Limits: 3,000 requests/min and 2 million tokens/min.

- By requests: 3,000/min = 50/s → 10^7 ÷ 50 = 200,000 s ≈ **55 hours**.
- By tokens: 10^7 × 1,500 = 1.5 × 10^10 tokens ÷ 2 × 10^6 per min = 7,500 min = **125 hours**.
- **Tokens bind.** Real rate = 2,000,000 ÷ 1,500 ≈ 1,333 requests/min ≈ 22/s.
- In flight = 22 × 2 = **44 concurrent calls**. A handful of workers. Compute is not the problem.
- So: adding workers does nothing. The levers are the cache, deduplication, a cheap filter first, shorter
  prompts, the batch endpoint, more quota.
- If 30% of inputs are duplicates and a cheap filter drops half of the rest: 3.5 million calls → 44 hours.

## Worked example 2: job system

100,000 jobs per day, mean run time 20 minutes, heartbeat every 10 s.

- Submit rate: 10^5 ÷ 10^5 s ≈ **1.2 per second** (peak maybe 10×).
- Running at once: 1.2 × 1,200 s ≈ **1,400 jobs**. With 4 slots per worker and 30% headroom: ~450 workers.
- Heartbeats: 1,400 ÷ 10 = **140 writes/s**. One database handles this. At 100× it does not: 14,000
  writes/s of heartbeats is the first thing to move out of the database.
- Storage: 10^5 rows/day × 2 KB × 365 ≈ **73 GB per year**. Small. Logs are the large part: put them in the
  object store.

## Worked example 3: rollouts

1 million tasks, 8 rollouts per task, 10 minutes per rollout, one sandbox each.

- 8 million rollouts × 600 s = 4.8 × 10^9 sandbox-seconds.
- With 50,000 sandboxes at once: 96,000 s ≈ **27 hours**.
- Sandbox starts: 50,000 ÷ 600 s ≈ **83 starts per second** in steady state.
- Model calls: 30 steps per rollout, 50,000 rollouts in flight, one step per 20 s → **2,500 requests/s** to
  the inference service. That is the likely bottleneck, not the sandboxes.

## How to say it

"Let me check which limit binds. By requests it is 55 hours, by tokens 125 hours, so tokens bind and the
real rate is about 22 per second. That means about 44 calls in flight, so workers are not the bottleneck
and I should spend the design on the cache and the limiter."
