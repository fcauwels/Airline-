from ae4423.mcf.node import Node


class Edge:
    def __init__(self, origin: Node, destination: Node, cost: float, capacity: int):
        self.orig: Node = origin
        self.dest: Node = destination
        self.cost: float = cost
        self.capacity: int = capacity
