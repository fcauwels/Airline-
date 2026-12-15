from stagecoach.station import Station


class Solution:
    """Solution to subproblem corresponding to a given station"""
    def __init__(self, station: Station):
        self.station: Station = station
        self.next_station: Station | None = None
        self.total_cost: float = float('inf')
