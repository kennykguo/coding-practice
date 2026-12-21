def clusters(points, d):
    # for every element, check it with it's neighbours
    from collections import deque
    
    seen = set()
    q = deque([])
    n = len(points)
    # create the distance matrix
    matrix = [[0 for _ in range(n)] for j in range(n)]
    for i, point1 in enumerate(points):
        for j, point2 in enumerate(points):
            distance = ((point1[0] - point2[0]) ** 2 + (point1[1] - point2[1]) ** 2 + (point1[2] - point2[2]) ** 2) **(0.5)
            matrix[i][j] = distance
    res = []
    
    print(matrix)
    
    for i in range(len(points)):
        if i in seen:
            continue
        
        # add to deque
        q.append(i) # add the index of the point
        current = [i]
        seen.add(i)
        print(points[i])
        
        while q: # while there are still entries
            idx = q.popleft() # pop from the queue
            for j in range(len(matrix[i])): # index into that row
                if matrix[idx][j] < d and i != j and j not in seen:
                    # checks correct distance is less, not checking current value, and that we didn't perform bfs on that vlaue
                    
                    current.append(j) # add to the current list
                    q.append(j) # check with bfs
                    seen.add(j) # indicate that we should skip it later when comparing, we already added it to something
        
        res.append(current)           
     
    return res
    
    


# ---- your tests ----
n = 5
# create the distance matrix
# matrix = [[] for _ in range(n) for _ in range(n)]

# print(matrix)
# print(len(matrix))
# print(len(matrix[0]))

# list1 = [[0 for _ in range(n)] for i in range(n)]
# print(list1)

example = [(0, 0, 0), (2, 0, 0), (4, 0, 0), (7, 0, 0)]
res = clusters(example, 3)

print("res", res)
