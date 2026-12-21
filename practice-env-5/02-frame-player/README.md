# 02 · Frame Player

**Priority: highest. Time box: 45 min (Part 1 ≈ 30, Part 2 ≈ 10, follow-ups 5).**

You get a player object with two methods:

- `player.read()` reads and returns the next frame of a video. It returns `None` at the end of the video.
  It can take a different time on each call.
- `player.render(frame)` shows one frame on the screen.

**Neither method is thread-safe.**

Write the function that runs when the user clicks "play":

```python
def play(player, fps=25, buffer_size=8, exclusive=True) -> None: ...
```

## Part 1: `exclusive=True`

- Render every frame, from the first to the last, in order. Do not lose or repeat a frame.
- Render at a strict rate of `fps` frames per second. Frame `i` must start at
  `(start of frame 0) + i / fps`. At 25 fps that is one frame each 40 ms. The checker accepts a start that is
  up to 3 ms early or 25 ms late. Errors must not add up: frame 500 has the same limits as frame 5.
- No two player calls can overlap: not two reads, not two renders, **not a read and a render**.
- Do not read more than `buffer_size` frames ahead of the display. A real video does not fit in memory.
- `play` returns after the last frame is rendered. Every thread that it started has ended.
- Do not call `read()` again after it returns `None`.

In Part 1 each read is short (less than 10 ms).

## Part 2: `exclusive=False`

Now a read **can** overlap a render (they use different state). Two reads still cannot overlap, and two
renders still cannot overlap. Some reads take 70 ms, longer than one frame period. The display must stay on
schedule: read ahead into the buffer while the reads are fast.

## Clarify first

These questions are the important part of the problem. In one report, a candidate found a stricter
requirement near the end of the session and failed because of it.

- "Not thread-safe": can a read overlap a render, or do they share state? (This is Part 1 against Part 2.)
- "Strict 25 fps": is the rate measured from the start of each render? What is the tolerance? What must
  happen when a frame is late: show it late, or drop it?
- How long can `read` and `render` take? Is the average read faster than 40 ms? (If not, no design can do it.)
- How much can I buffer? Can I read some frames before playback starts?
- Must `render` run on a specific thread (a UI thread)?
- Can the user click play two times, or stop the video?

## Follow-ups (answer aloud)

1. With `exclusive=True`, does the second thread make playback faster? (No: all player calls are serial.
   One thread that reads between deadlines can do the same work. Say this. Then say what the buffer gives
   you when the overlap is allowed.)
2. With `exclusive=True`, a render can wait for a read that holds the lock. How late can a frame be?
   How can the reader avoid this? (Do not start a read when the next deadline is near.)
3. What happens if `render` alone takes 50 ms? What if the buffer is empty at a deadline?
4. Why `time.monotonic()` and not `time.time()`? Why `next_due += period` and not `sleep(period)`?
5. How does the display thread tell "the buffer is empty now" from "the video has ended"?
6. Add `stop()`. Which thread can be blocked where, and how do you wake it up?
