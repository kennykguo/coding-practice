class Node:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.next = None
        self.prev = None


class LRUCache:
    def __init__(self, capacity: int):
        self.cache = {}
        self.capacity = capacity
        self.head = None
        self.tail = None

    def insert_head(self, node):
        # zero nodes
        if self.head:
            self.head.prev = node
        node.next = self.head
        node.prev = None
        self.head = node
        # one node in dll
        if not self.tail:
            self.tail = self.head

    def remove_node(self, node):
        # edge cases, remove at front
        # change the head pointer
        if node.prev:
            node.prev.next = node.next
        else:
            # head changes
            self.head = self.head.next
        # edge cases, remove at the back
        if node.next:
            node.next.prev = node.prev
        else:
            # tail changes
            self.tail = self.tail.prev

        node.next = None
        node.prev = None



    def get(self, key: int) -> int:
        if key not in self.cache:
            return -1
        # key exists
        node = self.cache[key]
        self.remove_node(node)
        self.insert_head(node)
        return node.value

    def put(self, key: int, value: int) -> None:
        if key in self.cache:
            node = self.cache[key] 
            self.remove_node(node)
            self.insert_head(node)
            node.value = value
            return

        # new key
        if len(self.cache) == self.capacity:
            node = self.tail
            self.remove_node(self.tail)
            del self.cache[node.key]

        node = Node(key, value)
        self.insert_head(node)
        self.cache[key] = node
