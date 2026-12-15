from pathlib import Path

from openpyxl import load_workbook
import pandas as pd

from ae4423.mcf.commodity import Commodity
from ae4423.mcf.edge import Edge
from ae4423.mcf.node import Node


def read_graph_excel(path: Path) -> tuple[list[Node], list[Edge], list[Commodity]]:
    """
    Reads input graph from an Excel file using only openpyxl

    Relies on column orders and headers. Not a very robust solution. See read_graph_excel_pandas.
    """
    wb = load_workbook(path)
    # Read spreadsheet data (cell values only) and skip header row (min_row=2)
    edge_data = list(wb['Edges'].iter_rows(min_row=2, values_only=True))
    commodity_data = list(wb['Commodities'].iter_rows(min_row=2, values_only=True))

    # Gather node identifiers from OriginId and CellId columns.
    node_ids: set[int] = set()
    for row in edge_data:
        (_, orig_id, dest_id, _, _) = row
        node_ids.add(int(orig_id))
        node_ids.add(int(dest_id))

    # Create a dict with node names for building edges and commodities
    node_map: dict[int, Node] = {node_id: Node(node_id) for node_id in node_ids}
    nodes: list[Node] = list(node_map.values())

    # Create edges
    edges: list[Edge] = []
    for (edge_id, orig_id, dest_id, cost, capacity) in edge_data:
        edges.append(Edge(node_map[int(orig_id)], node_map[int(dest_id)], float(cost), int(capacity)))
    # Create commodities
    # TODO Commodity ID present in file but discarded here?
    commodities: list[Commodity] = []
    for (_, orig_id, dest_id, quantity) in commodity_data:
        commodities.append(Commodity(node_map[int(orig_id)], node_map[int(dest_id)], int(quantity)))

    return nodes, edges, commodities


def read_graph_excel_pandas(path: Path) -> tuple[list[Node], list[Edge], list[Commodity]]:
    """
    Reads input graph from an Excel file using pandas.read_excel().

    Alternatively, use [Polars](https://pola.rs/).
    """
    # Read sheets into DataFrames
    edges_df = pd.read_excel(path, sheet_name="Edges")
    commodities_df = pd.read_excel(path, sheet_name="Commodities")

    # Gather node identifiers from OriginId and DestId columns
    node_ids: set[int] = set(edges_df["OriginId"]).union(edges_df["DestinationId"])

    # Create a dict with node names for building edges and commodities
    node_map: dict[int, Node] = {int(node_id): Node(int(node_id)) for node_id in node_ids}
    nodes: list[Node] = list(node_map.values())

    # Create edges
    edges: list[Edge] = [
        Edge(
            node_map[int(row["OriginId"])],
            node_map[int(row["DestinationId"])],
            float(row["Cost"]),
            int(row["Capacity"]),
        )
        for _, row in edges_df.iterrows()
    ]

    # Create commodities
    commodities: list[Commodity] = [
        Commodity(
            node_map[int(row["OriginId"])],
            node_map[int(row["DestinationId"])],
            int(row["Quantity"]),
        )
        for _, row in commodities_df.iterrows()
    ]

    return nodes, edges, commodities
