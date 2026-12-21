"""Reference: grid reveal (breadth-first search over hidden empty cells)."""
from collections import deque


def reveal(board, click):
    r, c = click
    if board[r][c] == "M":
        board[r][c] = "X"
        return board
    if board[r][c] != "E":
        return board
    rows, cols = len(board), len(board[0])
    board[r][c] = "B"                             # mark when queued, so a cell is queued one time
    q = deque([(r, c)])
    while q:
        r, c = q.popleft()
        near = [(r + dr, c + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)
                if (dr or dc) and 0 <= r + dr < rows and 0 <= c + dc < cols]
        mines = sum(board[a][b] == "M" for a, b in near)
        if mines:
            board[r][c] = str(mines)              # a numbered cell stops the spread
        else:
            for a, b in near:
                if board[a][b] == "E":
                    board[a][b] = "B"
                    q.append((a, b))
    return board


def reveal_all(board):
    rows, cols = len(board), len(board[0])
    out = [row[:] for row in board]
    for r in range(rows):
        for c in range(cols):
            if board[r][c] == "E":
                mines = sum(board[a][b] == "M"
                            for a in range(max(0, r - 1), min(rows, r + 2))
                            for b in range(max(0, c - 1), min(cols, c + 2)))
                out[r][c] = str(mines) if mines else "B"
    return out
