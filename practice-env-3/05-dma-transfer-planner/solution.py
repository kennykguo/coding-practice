def plan_transfers(src_lengths: list[int], dst_capacities: list[int],
                   max_burst: int = 0) -> list[tuple[int, int, int, int, int]]:
    """Return (src, src_offset, dst, dst_offset, length) copies in stream order.
    Part 2: if max_burst > 0, no copy may be longer than max_burst."""
    raise NotImplementedError


if __name__ == "__main__":
    # Quick checks of your own, the way you would in the interview editor. Then run: python3 test.py
    pass
