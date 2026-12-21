# 06 · Grid Reveal

**Priority: high. Time box: 30 min.**

A board is a grid of characters:

- `"M"` hidden mine, `"E"` hidden empty cell
- `"B"` revealed cell with no mine next to it, `"1"` to `"8"` revealed cell with that number of mines next to
  it (8 directions), `"X"` revealed mine

One report gives this problem in two parts, in this order.

## Part 1: show the complete board

```python
def reveal_all(board: list[list[str]]) -> list[list[str]]: ...
```

There is no click. Return a new board in which each `"E"` is `"B"` or its digit. Each `"M"` stays `"M"`.

## Part 2: one click

```python
def reveal(board: list[list[str]], click: tuple[int, int]) -> list[list[str]]: ...
```

Apply one click at `(row, col)` and return the board (you can change it in place).

- Click on `"M"`: it becomes `"X"`. Nothing else changes.
- Click on `"E"` with one or more mines next to it: it becomes the digit. Nothing else changes.
- Click on `"E"` with no mines next to it: it becomes `"B"`, and each hidden cell next to it is revealed by
  the same rules (so the area spreads until it reaches numbered cells).
- Click on a revealed cell: nothing changes.

## Example

```
E E E E E        B 1 E 1 B
E E M E E   →    B 1 M 1 B      click (3, 0)
E E E E E        B 1 1 1 B
E E E E E        B B B B B
```

## Constraints

Up to 300 × 300 cells. A recursive solution reaches Python's recursion limit: use a queue or a stack.

## Follow-ups (answer aloud)

1. Time and space complexity. Why is each cell processed one time?
2. Write `new_board(rows, cols, mines)` that puts the mines at random positions, each layout equally likely.
3. How do you know that the player has won?
