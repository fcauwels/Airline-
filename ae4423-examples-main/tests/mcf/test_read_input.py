from pathlib import Path

from ae4423.mcf.read_input import read_graph_excel, read_graph_excel_pandas


def test_read_graph_excel():
    # Ideally test on a specific and representative test file. Here we reuse the one in the example.
    test_file = Path(__file__).parent / "../../data/multi-commodity-flow-graph.xlsx"
    nodes, edges, commodities = read_graph_excel(test_file)
    assert len(nodes) == 5
    assert len(edges) == 7
    assert len(commodities) == 4

    assert nodes[2].node_id == 2
    assert edges[1].orig == nodes[0]
    assert edges[1].dest == nodes[2]
    assert commodities[3].quantity == 5
    # ...


def test_read_graph_excel_pandas():
    # Identical test for pandas function.
    test_file = Path(__file__).parent / "../../data/multi-commodity-flow-graph.xlsx"
    nodes, edges, commodities = read_graph_excel_pandas(test_file)
    assert len(nodes) == 5
    assert len(edges) == 7
    assert len(commodities) == 4

    assert nodes[2].node_id == 2
    assert edges[1].orig == nodes[0]
    assert edges[1].dest == nodes[2]
    assert commodities[3].quantity == 5
    # ...
