from ae4423.mcf.node import Node


class Commodity:
    def __init__(self, origin: Node, destination: Node, quantity: int):
        self.orig: Node = origin
        self.dest: Node = destination
        self.quantity: int = quantity
