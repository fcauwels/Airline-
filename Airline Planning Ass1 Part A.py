from gurobipy import *
import openpyxl
from pathlib import Path
import numpy as np
import pandas as pd

#%%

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
        'runway': ws.cell(8, col).value,        #[m]
        'slots': ws.cell(9, col).value          #number per week 
    }
    

# Make number of slots inf for Hub 
for airport in Airports:
    for key, value in airport_data[airport].items():

        if value == '-':
            airport_data[airport][key] = float('inf')

        elif value is not None:
            try:
                airport_data[airport][key] = float(value)
            except (ValueError, TypeError):
                pass
            

# --- Demand matrix --- 
demand = []

for row in range(13, 33):
    demand_row = []

    for col in range(3, 23):
        demand_row.append(ws.cell(row, col).value)

    demand.append(demand_row)

# Dictionary with demand between airports
q = {
    (Airports[i], Airports[j]): demand[i][j]
    for i in range(len(Airports))
    for j in range(len(Airports))
}
        
# --- Distance matrix --- 
d = {}
R_E = 6371                                      #Radius earth appendix C [Km]

for i in Airports:
    for j in Airports:

        # Convert latitude and longitude from degrees to radians
        phi_i = np.radians(airport_data[i]['latitude'])
        phi_j = np.radians(airport_data[j]['latitude'])
        lambda_i = np.radians(airport_data[i]['longitude'])
        lambda_j = np.radians(airport_data[j]['longitude'])

        # Haversine formula (16) 
        delta_sigma = 2 * np.arcsin(np.sqrt( np.sin((phi_i - phi_j) / 2)**2 + np.cos(phi_i) * np.cos(phi_j) * np.sin((lambda_i - lambda_j) / 2)**2))

        # Distance in km
        d[i, j] = R_E * delta_sigma
 
#%%    
#---Model----
model = Model('Network & Fleet')

#---Parameters---
s       = [45, 70, 150, 20, 48]         #seats
LF      = 0.8                           #loadfactor
v       = [550, 820, 850, 350, 480]     #speed [Km/h]
BT      = [12, 12, 10, 9, 9]            #Blocktime [h]
TAT     = [25, 35, 45, 20, 25]          #turnaround time [min]
TATADD  = [0, 0, 0, 20, 45]             #addition charging time [min]
H       = 'EDDF'                        #Hub is Frankfurt 
g = {
    airport: 0 if airport == H else 1
    for airport in Airports
}                                       #binairy indicator 
LS      = {
    airport: airport_data[airport]['slots']
    for airport in Airports}
gammatransfer = 0.8                     #Yield multiplier
Rw      = {
    airport: airport_data[airport]['runway']
    for airport in Airports}
RwReq   = [1400, 1600, 1800, 750, 950]  #runway lenght per aircraft [m]
Clease  = [15000, 34000, 80000, 10000, 16000] #weekly aircraft lease cost [€]
Cop     = [300, 600, 1250, 90, 120]     #fixed operating cost [€]
ctimeparam  = [750, 775, 1400, 750, 750] #time cost parameter [€/h]
cfuelparam  = [1, 2, 3.75, 0, 0]        #fuel cost parameter [gallon/km]
f       = 1.42                          #fuel cost [€/gallon]
e       = 0.07                          #energy price [€/kWh]
G       = [0, 0, 0, 2130, 8216]         #Battery capacity [kWh]
Range   = [1500, 3300, 6300, 400, 1000] #range of aircraft [Km] 
alpha   = 0.7                           #operating cost discount factor 

#---Formula's---
Yield = {(i, j): 5.9 * d[i, j]**(-0.76) + 0.043
    for i in Airports
    for j in Airports if i != j}        #yield formula [€/RPK] (13)

Ctime = {(i, j, k): ctimeparam[k] * d[i, j] / v[k]
    for i in Airports
    for j in Airports if i != j
    for k in range(len(s))}             #time cost [€] ()

Cfuel = {(i, j, k): (cfuelparam[k] * f / 1.5) * d[i, j]
    for i in Airports
    for j in Airports if i != j
    for k in range(len(s))}             #fuel cost [€] ()

Cenergy = {(i, j, k): e * G[k] * d[i, j] / Range[k]
    for i in Airports
    for j in Airports if i != j
    for k in range(len(s))
    if G[k] > 0}                        #energy cost [€] ()

#---Set---
N       = Airports                      # Set of airports 
K       = list(range(0, 5, 1))          # Set of aircrafts
Kkero   = [0, 1, 2]                     #Set of kerosene aircrafts
Kelec   = [3, 4]                        #Set of electric aircrafts
Rotation = [(H, a, H)
    for a in N if a != H]               #Hub spoke hub rotation
Rotation += [(H, a, b, H)
    for a in N if a != H
    for b in N if b != H and a != b]    #triangular rotation  

R_index = range(len(Rotation))          #Numeric indices for rotations

R = {r: Rotation[r]
    for r in R_index}                   #Mapping between rotation indices and airport sequences

#---Decision Variables---
#direct passenger flow [pax/week]
x = {}
for i in N:
    for j in N:
        for r in R_index:
            x[i, j, r] = model.addVar(vtype=GRB.INTEGER, 
                                      lb=0, 
                                      name=f"x_{i}_{j}_{r}")
            
#transfer passenger flow [pax/week] 
w = {} 
for i in N:
    for j in N:
        for r in R_index:
            for r_prime in R_index: 
                w[i, j, r, r_prime] = model.addVar(vtype=GRB.INTEGER, 
                                      lb=0, 
                                      name=f"w_{i}_{j}_{r}_{r_prime}")
                
#Number of flights [flights/week]
z = {}
for k in K:
    for r in R_index:
        z[k, r] = model.addVar(vtype=GRB.INTEGER, 
                              lb=0, 
                              name=f"z_{k}_{r}")
    
#Number of aircrafts 
AC = {}
for k in K:
    AC[k] = model.addVar(vtype=GRB.INTEGER, 
                          lb=0, 
                          name=f"AC_{k}")
    
model.update()

#%%

#Revenue 
Revenue = quicksum(Yield[i, j] * d[i, j] * (
        quicksum(x[i, j, r] for r in R_index)
        +
        gammatransfer * quicksum( w[i, j, r, r_prime]
            for r in R_index
            for r_prime in R_index))
    for i in N
    for j in N if i != j)


#Costs
Costs = quicksum(
    Clease[k] * AC[k]
    +
    quicksum(z[k, r] * quicksum(
            Cenergy.get((a, b, k), 0)
            +
            (alpha + (1 - alpha) * g[a] * g[b])
            * (Cop[k] + Ctime[a, b, k] + Cfuel[a, b, k])
            for a, b in zip(rotation[r][:-1], rotation[r][1:]))
        for r in R_index)
    for k in K)

# Maximize profit
obj = Revenue - Costs

model.setObjective(obj, GRB.MAXIMIZE)
model.update()

#%%


 





