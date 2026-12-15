from pathlib import Path

from ae4423.mcf.graph import Graph
from ae4423.mcf.mcf_optimizer import McfOptimizer
from ae4423.mcf.read_input import read_graph_excel


def main():
    graph_path = Path(__file__).parent / '../../data/multi-commodity-flow-graph.xlsx'
    nodes, edges, commodities = read_graph_excel(graph_path)

    # Basic input data validation
    assert len(nodes) != 0, "No nodes present in file"
    assert len(edges) != 0, "No edges present in file"
    assert len(commodities) != 0, "No commodities present in file"

    graph = Graph(nodes=nodes, edges=edges)
    optimizer = McfOptimizer(graph, commodities)
    optimizer.optimize()
    optimizer.check_model_status()
    optimizer.print_model_results()


if __name__ == '__main__':
    main()