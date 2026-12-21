"""Reference: free intervals (sort, then sweep with the furthest covered point)."""


def free_intervals(busy, start, end):
    out = []
    covered = start                               # everything before this point is handled
    for s, e in sorted(busy):
        if s >= end:
            break
        if s > covered:
            out.append([covered, s])
        covered = max(covered, e)
    if covered < end:
        out.append([covered, end])
    return out
