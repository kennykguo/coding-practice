"""Reference: mirror line. The line must be at x = (min_x + max_x) / 2."""


def is_reflected(points):
    if not points:
        return True
    seen = {(x, y) for x, y in points}
    total = min(x for x, _ in seen) + max(x for x, _ in seen)   # x + mirror_x; stays an integer
    return all((total - x, y) in seen for x, y in seen)
