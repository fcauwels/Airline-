from gurobipy import *
import openpyxl
from pathlib import Path
import numpy as np
import pandas as pd

# --- Importing the datafile ---
folder = Path(r"C:\Users\fleur\OneDrive\Documents\Fleur\TU Delft\TIL\Airline Planning\Assignment 1\Problem 1 - Data")
filename = "DemandGroup35.xlsx"
filepath = folder / filename


# --- Load Excel file ---
wb = openpyxl.load_workbook(filepath, data_only=True)
ws = wb["Group 35"]

# --- Airport data --- 
Airports = []
airport_data = {}

for col in range(3, 23):

    name = ws.cell(4, col).value
    ICAO = ws.cell(5, col).value

    Airports.append(ICAO)

    airport_data[ICAO] = {
        'name': name,
        'latitude': ws.cell(6, col).value,
        'longitude': ws.cell(7, col).value,
        'runway': ws.cell(8, col).value,
        'slots': ws.cell(9, col).value
    }

# Convert airport data to numeric values where possible
for airport in Airports:
    for key, value in airport_data[airport].items():

        if value == '-':
            airport_data[airport][key] = None

        elif value is not None:
            try:
                airport_data[airport][key] = float(value)
            except (ValueError, TypeError):
                pass

# --- Demand matrix --- 
q = []

for row in range(13, 33):
    demand_row = []

    for col in range(3, 23):
        demand_row.append(ws.cell(row, col).value)

    q.append(demand_row)

# Dictionary with demand between airports
demand = {}

for i in range(len(Airports)):
    for j in range(len(Airports)):
        demand[Airports[i], Airports[j]] = q[i][j]
        
# --- Distance matrix --- 
d = np.zeros((len(Airports), len(Airports)))
R_E = 6371

for i in Airports:
    for j in Airports:

        # Convert latitude and longitude from degrees to radians
        phi_i = np.radians(airport_data[i]['latitude'])
        phi_j = np.radians(airport_data[j]['latitude'])
        lambda_i = np.radians(airport_data[i]['longitude'])
        lambda_j = np.radians(airport_data[j]['longitude'])

        # Haversine formula
        delta_sigma = 2 * np.arcsin(np.sqrt( np.sin((phi_i - phi_j) / 2)**2 + np.cos(phi_i) * np.cos(phi_j) * np.sin((lambda_i - lambda_j) / 2)**2))

        # Distance in km
        d[Airports.index(i), Airports.index(j)] = R_E * delta_sigma
    
