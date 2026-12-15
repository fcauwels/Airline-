from pathlib import Path
import pandas as pd

from stagecoach.arc import Arc
from stagecoach.station import Station


def read_network_excel(path: Path) -> tuple[list[Station], list[Arc]]:
    stations_df = pd.read_excel(path, sheet_name="Stations")
    arcs_df = pd.read_excel(path, sheet_name="Arcs")

    station_map: dict[str, Station] = {
        row['Name']: Station(name=row['Name'], stage=row['Stage'])
    for _, row in stations_df.iterrows() }
    stations: list[Station] = list(station_map.values())

    # Create arcs
    arcs: list[Arc] = [
        Arc(
            origin=station_map[row["OriginId"]],
            destination=station_map[row["DestinationId"]],
            cost=float(row['Cost']))
        for _, row in arcs_df.iterrows()
    ]

    # Check if the network is correct
    # Ensure there is only one start
    if len([s for s in stations if s.stage == 1]) > 1:
        raise RuntimeError('More than one start station found (stage=1).')
    # Ensure there is only one end
    max_stage = max([s.stage for s in stations])
    if len([s for s in stations if s.stage == max_stage]) > 1:
        raise RuntimeError(f'More than one end station found (stage={max_stage}).')

    return stations, arcs
