# 03 · Buffered File Reader

**Priority: high. Time box: 35 min (Part 1 ≈ 25, Part 2 ≈ 10).** "File IO" is a listed phone-screen topic.
The exact prompt is not public. This is the classic "read N characters given read4, called many times"
problem, with strings in place of the char buffer, plus a `read_line` part.

You get a function `read4()`. Each call returns the next **1 to 4** characters of a file as a `str`, and `""`
at the end of the file. Build a reader on top of it.

```python
class BufferedReader:
    def __init__(self, read4): ...
    def read(self, n: int) -> str: ...
    def read_line(self) -> str: ...        # Part 2
```

## Part 1: `read(n)`

- Return the next `n` characters of the file. Return fewer only at the end of the file (`""` when nothing is
  left). `read(0)` returns `""`.
- `read` is called many times. Characters that `read4` delivered but that one call did not need belong to
  the next call. Do not lose them.
- **Read-ahead rule:** call `read4` only when the characters you already hold cannot finish the current call.
  So you never hold more than 3 unused characters between calls, and `__init__` reads nothing. The judge
  checks this after every call (verdict `RULE BROKEN`).

## Part 2: `read_line()`

Return the characters up to and including the next `"\n"`. If no `"\n"` is left, return the rest of the file
(`""` at the end). `read` and `read_line` share the same position in the file.

## Examples

File `"abcdef"`:

```
read(1) -> "a"     read4() gives "abcd"; return "a", hold "bcd"
read(3) -> "bcd"   no read4 call: the held chars are enough
read(5) -> "ef"    read4() gives "ef", read4() gives "" (end of file)
read(2) -> ""
```

File `"ab\ncd\n\nlast"` (Part 2):

```
read_line() -> "ab\n"   read4() gives "ab\nc"; hold "c"
read(1)     -> "c"
read_line() -> "d\n"    read4() gives "d\n\nl"; hold "\nl"
read_line() -> "\n"
read_line() -> "last"   read4() gives "ast", then ""
read_line() -> ""
```

## Constraints

- File length up to about `2·10^5` characters, including one line of `10^5` characters. Up to `2·10^4` calls,
  `0 <= n <= 50`.

## Clarify first

- What does `read4` return at the end of the file? Can a call return fewer than 4 chars before the end?
- Is `read` called once or many times? Many times is why you need the buffer.
- In C the signature is `read(char *buf, int n)`. Who allocates `buf`? Can `n` be larger than `buf`?

## Follow-ups to answer aloud

1. Why does this matter in real systems? Each `read4` stands for a system call or a device transfer. A buffer
   turns many small reads into a few large ones. (This is what Python's `io.BufferedReader` does.)
2. Your `read_line` on a 1 GB line: what is the memory cost? How would you cap it?
3. How do you avoid O(n²) string building? (Collect pieces in a list and `"".join` them.)
4. Two threads share one reader. What can go wrong, and where does the lock go?
5. You process a 50 GB trace file line by line. Which parts of your design still work?
