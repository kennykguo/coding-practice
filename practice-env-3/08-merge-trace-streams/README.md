# 08 · Merge Trace Streams

**Optional. Time box: 30 min.** Merge K Sorted Lists as a trace-tool question, with inputs that
are too large to load into memory.

```python
def merge_streams(streams: list[Iterator[tuple[int, str]]]) -> Iterator[tuple[int, int, str]]
```

Each device writes its own trace: a stream of `(timestamp, name)` events in non-decreasing timestamp order.
Merge `k` streams into one ordered trace.

- Yield `(timestamp, device, name)`, where `device` is the index of the stream.
- Order by timestamp. Ties go to the lower device index. Events from the same device keep their original order.
- The streams are **iterators**: you can only call `next()` on them (no `len()`, no indexing).
- **Lazy rule:** write a generator (`yield`). When you yield the `j`-th event, you can have pulled at most
  `k + j` events from all streams together. Reading everything and sorting breaks the rule
  (verdict `RULE BROKEN`).

## Example

```
streams (as lists for display):
  device 0: (0,"dma"), (5,"matmul")
  device 1: (1,"load"), (5,"store"), (5,"sync")
  device 2: (empty)

yields: (0,0,"dma"), (1,1,"load"), (5,0,"matmul"), (5,1,"store"), (5,1,"sync")
```

## Constraints

- Up to `2000` streams. Up to about `6·10^4` events in all. Streams can be empty.

## Clarify first

- How are ties ordered? Can a stream be empty? Can one stream have equal timestamps?
- Must the output be streamed, or can it be a list? (Here: streamed.)

## Follow-ups to answer aloud

1. Complexity: O(N log k) time and O(k) memory. Compare with "concatenate and sort": O(N log N) time, O(N)
   memory.
2. In Python, why must the heap entry be `(timestamp, device, ...)` and not `(timestamp, name, ...)` or
   `(timestamp, iterator)`? (Ties must be decided by a field you choose, and iterators cannot be compared.)
3. One device's clock is 3 µs ahead. Where do you apply a per-device offset?
4. A stream is out of order (a bug in the tracer). How do you detect it and report it?
5. How would you write the output in the common trace-event JSON format, so a trace viewer can open it?
