def clusters(points, d):
    # for every element, check it with it's neighbours
    from collections import deque
    
    seen = set()
    q = deque([])
    n = len(points)
#     # create the distance matrix
#     matrix = [[0 for _ in range(n)] for j in range(n)]
#     for i, point1 in enumerate(points):
#         for j, point2 in enumerate(points):
#             distance = ((point1[0] - point2[0]) ** 2 + (point1[1] - point2[1]) ** 2 + (point1[2] - point2[2]) ** 2) **(0.5)
#             matrix[i][j] = distance
    res = []
#     print(matrix)
    
    # perform spatial hashing for faster solution
    
    spatial_hash = {}
    # coordinates in xyz of the box -> list
    for i, point in enumerate(points):
        if (point[0] // d, point[1] //d, point[2] // d) not in spatial_hash:
            spatial_hash[(point[0] // d, point[1] //d, point[2] // d)] = []
        spatial_hash[(point[0] // d, point[1] //d, point[2] // d)].append(i)
    
    print(spatial_hash)
    
    # below code is adapted:
    # uses points, seen, q, and matrix
    
    # loop over all points
    for i in range(len(points)):
        if i in seen:
            continue
        
        # get the box coords hash
        box_coords = (points[i][0] // d, points[i][1] // d, points[i][2] // d)
        current_points = get_neighbours(spatial_hash, box_coords) # get the neighbours
        q.append(i) # add the index of the point
        current = [i] # start with that in the current set
        seen.add(i) # perform bfs, and mark it
        
        while q: # while there are still entries
            idx = q.popleft() # pop from the queue, idx into points
            for j in current_points: # go through all potential points gathered
                point1 = points[idx]
                point2 = points[j]
                distance = ((point1[0] - point2[0]) ** 2 + (point1[1] - point2[1]) ** 2 + (point1[2] - point2[2]) ** 2) **(0.5)
                
                if distance < d and idx != j and j not in seen:
                    # checks correct distance is less, not checking current value, and that we didn't perform bfs on that vlaue
                    current.append(j) # add to the current list
                    q.append(j) # check with bfs
                    seen.add(j) # indicate that we should skip it later when comparing, we already added it to something
                    
                    new_box_coord = point2[0] // d, point2[1] // d, point2[2] // d
                    new_points = get_neighbours(spatial_hash, new_box_coord)
                    current_points.extend(new_points)
                    current_points = list(set(current_points))
                    
                    
        res.append(current)           
     
    return res
    
def get_neighbours(spatial_hash, box_coords):
    res = []
    for dx in [-1, 0, 1]:
        for dy in [-1, 0, 1]:
            for dz in [-1, 0, 1]:
                # look at the entries in the boxes
                new_box_coords = (box_coords[0] + dx, box_coords[1] + dy, box_coords[2] + dz)
                if new_box_coords in spatial_hash:
                    res.extend(spatial_hash[new_box_coords])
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
