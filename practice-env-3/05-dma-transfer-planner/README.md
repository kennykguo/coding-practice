# 05 · DMA Transfer Planner

**Priority: high. Time box: 45 min, as a timed mock.** An embedded-SWE candidate reported a DMA
transfer problem across write streams and destination regions of different sizes. This is a practice version
of that idea: offsets, partial copies, and boundary cases.

```python
def plan_transfers(src_lengths: list[int], dst_capacities: list[int],
                   max_burst: int = 0) -> list[tuple[int, int, int, int, int]]
```

A DMA engine copies one byte stream. The **source** is a list of regions with lengths `src_lengths`. Read in
order, they form one stream. The **destination** is a list of regions with capacities `dst_capacities`,
filled in order. Byte `i` of the source stream goes to position `i` of the destination space.

Return the transfers in stream order. A transfer is `(src, src_offset, dst, dst_offset, length)`: copy
`length` bytes from source region `src`, starting at offset `src_offset`, into destination region `dst`,
starting at offset `dst_offset`.

## Part 1

- A transfer cannot cross the end of a source region or a destination region.
- Make each transfer as long as possible: it ends only where a source region or a destination region ends.
- If the totals are different, copy `min(total source, total destination)` bytes and stop.
- Regions of length `0` are allowed. They never appear in a transfer. No transfer has length `0`.

## Part 2: burst limit

If `max_burst > 0`, no transfer can be longer than `max_burst` bytes. Split each long transfer into pieces of
exactly `max_burst` bytes, in order. The last piece can be shorter. `max_burst == 0` means no limit.

## Examples

```
src [8, 4], dst [5, 5, 2]
-> (0,0, 0,0, 5)   src 0 bytes 0-4  -> dst 0 bytes 0-4   (dst 0 is full)
   (0,5, 1,0, 3)   src 0 bytes 5-7  -> dst 1 bytes 0-2   (src 0 is done)
   (1,0, 1,3, 2)   src 1 bytes 0-1  -> dst 1 bytes 3-4   (dst 1 is full)
   (1,2, 2,0, 2)   src 1 bytes 2-3  -> dst 2 bytes 0-1
lengths 5, 3, 2, 2

src [3, 0, 6], dst [4, 0]
-> (0,0, 0,0, 3), (2,0, 0,3, 1)
   Only 4 bytes fit. Source region 1 is empty and is skipped.

src [10], dst [7, 7], max_burst 4          (Part 2)
-> (0,0, 0,0, 4), (0,4, 0,4, 3), (0,7, 1,0, 3)
```

## Constraints

- Up to `2·10^4` regions on each side. Each length is `0 .. 10^9`. Do not simulate byte by byte.
- The answer has at most about `10^5` transfers.

## Clarify first

- What happens if the totals differ? Is that an error or a partial copy?
- Can a region have length 0? Can lengths be negative (bad input)?
- Is the output a list, or should it be streamed to hardware descriptors one at a time?

## Follow-ups to answer aloud

1. Each destination region has a base address, and a transfer cannot cross a 4 KiB page boundary in the
   destination. What extra limit do you put on `length`? (The distance to the next page boundary.)
2. Source and destination are in the same memory and can overlap. When must you copy backwards? (The
   `memmove` problem.)
3. Hardware takes descriptors from a ring buffer of size 64. How would you turn this into a generator that
   the driver pulls from?
4. Complexity: O(regions + transfers). Why can't it be O(regions) with a burst limit?
