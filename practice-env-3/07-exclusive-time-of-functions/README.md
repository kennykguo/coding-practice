# 07 · Exclusive Time of Functions

**Optional. Time box: 30 min. Good as a full mock.** This is the standard Exclusive Time of Functions
problem. It is the core of a sampling-free
profiler: turn nested start/end events into the time each function spent on its own work.

```python
def exclusive_time(n: int, logs: list[str]) -> list[int]
```

A single-threaded program runs functions with ids `0 .. n-1`. Each log entry is `"{id}:start:{t}"` or
`"{id}:end:{t}"`, in time order.

- `"{id}:start:{t}"`: the function starts **at the beginning** of time unit `t`.
- `"{id}:end:{t}"`: the function ends **at the end** of time unit `t`. (So an end time is inclusive.)
- When a function calls another function, the caller pauses until the callee ends. Functions can call
  themselves (recursion).

The **exclusive time** of a function is the number of time units it ran itself, not counting time spent in
functions it called. Add up all calls of the same id. Return a list where index `i` is the exclusive time of
function `i`.

## Examples

```
n = 2, ["0:start:0","1:start:2","1:end:5","0:end:6"]                       -> [3, 4]
  0 runs units 0-1, 1 runs units 2-5, 0 runs unit 6.

n = 1, ["0:start:0","0:start:2","0:end:5","0:start:6","0:end:6","0:end:7"] -> [8]
  Recursion: all 8 units belong to function 0.

n = 2, ["0:start:0","0:start:2","0:end:5","1:start:6","1:end:6","0:end:7"] -> [7, 1]
```

## Constraints

- `1 <= n <= 100`, up to `6·10^4` log entries, timestamps up to about `10^6`.
- No two starts share a timestamp, and no two ends share a timestamp. Every start has a matching end.
- Calls can be nested about `2·10^4` deep, so a recursive solution overflows Python's stack. Use an explicit
  stack.

## Clarify first

- Is the end time inclusive? (Here, yes. Hand-trace one example to show you understand the off-by-one.)
- Can a function call itself? Can there be several top-level calls?
- Are the logs from one thread only?

## Follow-ups to answer aloud

1. Also return the **inclusive** time (time including callees) per function. What is different for recursion?
   (Count a recursive function's inclusive time only at its outermost call.)
2. Logs come from several threads, interleaved. What changes? (One stack per thread id.)
3. The logs are broken: an end with no start, or a start that never ends. How do you report it instead of
   crashing?
4. A flame graph: total time per **call path** (for example `main > step > matmul`) instead of per function.
   What would you use as the dictionary key?
