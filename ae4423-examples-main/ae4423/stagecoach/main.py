from pathlib import Path

from stagecoach.shortest_path_solver import ShortestPathSolver
from stagecoach.read_input import read_network_excel


def main():
    network_path = Path(__file__).parent / '../../data/stagecoach-network.xlsx'
    stations, arcs = read_network_excel(network_path)

    solver = ShortestPathSolver(stations, arcs)
    route, total_cost = solver.solve()

    print(f"route={route}, total_cost={total_cost}")


if __name__ == '__main__':
    main()
