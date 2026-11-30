from typing import Iterator


def merge_streams(streams: list[Iterator[tuple[int, str]]]) -> Iterator[tuple[int, int, str]]:
    """Each stream yields (timestamp, name) in timestamp order. Yield (timestamp, device, name)
    for all streams in one ordered sequence. Must be lazy: use yield."""
    raise NotImplementedError


if __name__ == "__main__":
    # Quick checks of your own, the way you would in the interview editor. Then run: python3 test.py
    pass
