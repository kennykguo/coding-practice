class BufferedReader:
    def __init__(self, read4):
        """read4() returns the next 1-4 chars of the file as a str, or "" at end of file."""
        self.read4 = read4

    def read(self, n: int) -> str:
        """Return the next n chars (fewer only at end of file)."""
        raise NotImplementedError

    def read_line(self) -> str:
        """Part 2. Return chars up to and including the next newline, or the rest of the file."""
        raise NotImplementedError


if __name__ == "__main__":
    # Quick checks of your own, the way you would in the interview editor. Then run: python3 test.py
    pass
