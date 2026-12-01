import heapq

class EventLoop:
    def __init__(self):
        self.heap = []
        self.id = 0
        self.clock = 0
        self.active_ids = set()

    def register(self, first_due: int, period: int, callback) -> int:
        heapq.heappush(self.heap, (first_due, self.id, period, callback))
        self.active_ids.add(self.id)
        temp = self.id
        self.id +=1
        return temp


    def run_until(self, t: int) -> None:
        while self.heap and self.heap[0][0] <= t:
            value = heapq.heappop(self.heap)
            cur_time = value[0]
            cur_id = value[1]
            period = value[2]
            callback = value[3]
            if cur_id not in self.active_ids:
                continue

            self.clock = cur_time
            if callback(cur_time):
                heapq.heappush(self.heap, (cur_time + period, cur_id, period, callback))
            else:
                if cur_id in self.active_ids:
                    self.active_ids.remove(cur_id)
        self.clock = t

    def cancel(self, event_id: int) -> bool:
        if event_id in self.active_ids:
            self.active_ids.remove(event_id)
            return True
        # not there
        return False
