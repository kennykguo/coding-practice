class Solution:
    def numIslands(self, grid: List[List[str]]) -> int:
        rows = len(grid)
        cols = len(grid[0])
        # visited = set()

        def bfs(r, c):
            if r >= 0 and r < rows and c >= 0 and c < cols and grid[r][c] != "0":
                # we have a valid part of an island
                # perform bfs on it
                                
                grid[r][c] = "0"
                
                print("hi")
                bfs(r, c + 1)
                bfs(r, c - 1)
                bfs(r + 1, c)
                bfs(r - 1, c)


        res = 0

        for i in range(rows):
            for j in range(cols):
                if grid[i][j] == "1":
                    bfs(i, j)
                    res +=1
        
        print(grid)
        return res