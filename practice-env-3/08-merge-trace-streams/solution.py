from typing import Iterator

import heapq

def merge_streams(streams: list[Iterator[tuple[int, str]]]) -> Iterator[tuple[int, int, str]]:
    """Each stream yields (timestamp, name) in timestamp order. Yield (timestamp, device, name)
    for all streams in one ordered sequence. Must be lazy: use yield."""
    heap = []

    for i in range(len(streams)):
        cur = get(streams[i])
        if cur == None:
             continue
        entry = (cur[0], i, cur[1]) # timestamp, device, name of operation
        heapq.heappush(heap, entry)

    print(heap)

    while heap: # while heap still has entries
        # pop the top of the heap
        cur = heapq.heappop(heap)
        # get current device id
        dev_id = cur[1]
        yield cur
        new_entry = get(streams[dev_id])
        if new_entry == None:
             continue
        entry = (new_entry[0], dev_id, new_entry[1]) # timestamp, device, name of operation
        heapq.heappush(heap, entry)

def get(it):
    try:
        x = next(it)
    except StopIteration:
       return None
    return x

def check(got, expected):
    print("ok" if got == expected else "fail")

stream0 = [(0,"dma"), (5,"matmul")]
stream1 = [(1,"load")]
temp = [iter(stream0), iter(stream1)]

res = merge_streams(temp)
res = list(res)
check(res, [(0,0,"dma"), (1,1,"load"), (5,0,"matmul")])
