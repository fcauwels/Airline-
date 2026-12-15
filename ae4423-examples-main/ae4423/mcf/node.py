class Node:
    def __init__(self, node_id):
        self.node_id: int = node_id

    def __repr__(self) -> str:
        return f"Node({self.node_id})"
