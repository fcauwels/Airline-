from typing import List

from ae4423.mcf.edge import Edge
from ae4423.mcf.node import Node


class Graph:
    """Custom graph class"""
    def __init__(self, nodes: List[Node], edges: List[Edge]):
        self.nodes: List[Node] = nodes
        self.edges: List[Edge] = edges

    def get_edges_to(self, node: Node) -> List[Edge]:
        return [edge for edge in self.edges if edge.dest == node]

    def get_edges_from(self, node: Node) -> List[Edge]:
        return [edge for edge in self.edges if edge.orig == node]
