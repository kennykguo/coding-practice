def busy_time(intervals: list[list[int]]) -> int:
    """intervals[i] = [start, end), unsorted, may overlap. Return the length of their union."""

    if not intervals:
        return 0

    intervals = sorted(intervals, key=lambda x: x[0])

    res = []
    left = intervals[0][0]
    right = intervals[0][1]


    for i in range(1, len(intervals)):
        # get the cur interval
        cur_left = intervals[i][0]
        cur_right = intervals[i][1]
        # check if overlaps
        if cur_left < right:
           # merge the interval
           right = max(right, cur_right)
        else: # does not overlap
            res.append([left, right])
            left = cur_left
            right = cur_right

    res.append([left, right])
    print(res) # quick check

    total = 0
    for i in range(len(res)):
       total += res[i][1] - res[i][0]
    return total


def check(got, expected):
    print ("pass" if got == expected else "fail")

check(busy_time([[0,4],[2,6],[8,10]]), 8)
