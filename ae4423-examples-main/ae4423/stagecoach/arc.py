from stagecoach.station import Station


class Arc:
    def __init__(self, origin: Station, destination: Station, cost: float):
        self.origin: Station = origin
        self.destination: Station = destination
        self.cost: float = cost

        # Ensure arc destination nodes have a later stage than their respective origin nodes
        if destination.stage <= origin.stage:
            raise ValueError(f'The destination node {destination} must be in a later stage than the origin {origin}.')

    def __repr__(self) -> str:
        return f'Arc(origin={self.origin}, destination={self.destination}, cost={self.cost})'
