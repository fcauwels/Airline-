# =============================================================================
# AE4423 – Airline Planning & Optimisation 2026/2027
# Assignment 1A - Network & Fleet Development with Electric Aircraft
# Pip Busser 5253993, Fleur Cauwels 5316154, Maartje Vennegoor 5375894
# Group 35
"'Numbers between () refer to the formula numbers in the report'"
# =============================================================================

from gurobipy import *
import openpyxl
from pathlib import Path
import numpy as np
import pandas as pd

# =============================================================================
# IMPORTING THE DATA FILE
# =============================================================================
Fleur_folder = Path(r"C:\Users\fleur\OneDrive\Documents\Fleur\TU Delft\TIL\Airline Planning\Assignment 1\Problem 1 - Data")
Pip_folder = Path(r"/Users/pipbusser/Desktop/Studie/TU Delft/Airline")

folder = Pip_folder if Pip_folder.exists() else Fleur_folder
filename = "DemandGroup35.xlsx"
filepath = folder / filename


# =============================================================================
# LOADING EXCEL FILE
# =============================================================================
wb = openpyxl.load_workbook(filepath, data_only=True)
ws = wb["Group 35"]

# =============================================================================
# AIRPORT DATA
# =============================================================================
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
        'slots': ws.cell(9, col).value          #number of slots per week 
    }
    

#Make number of slots inf for Hub 
for airport in Airports:
    for key, value in airport_data[airport].items():

        if value == '-':
            airport_data[airport][key] = float('inf')

        elif value is not None:
            try:
                airport_data[airport][key] = float(value)
            except (ValueError, TypeError):
                pass
            

# =============================================================================
# DEMAND MATRIX
# =============================================================================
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
        
# =============================================================================
# DISTANCE MATRIX
# =============================================================================
d = {}
R_E = 6371                        #Radius earth appendix C [km]

for i in Airports:
    for j in Airports:

        # Convert latitude and longitude from degrees to radians
        phi_i = np.radians(airport_data[i]['latitude'])
        phi_j = np.radians(airport_data[j]['latitude'])
        lambda_i = np.radians(airport_data[i]['longitude'])
        lambda_j = np.radians(airport_data[j]['longitude'])

        # Haversine formula (15) 
        delta_sigma = 2 * np.arcsin(np.sqrt( 
            np.sin((phi_i - phi_j) / 2)**2
            + np.cos(phi_i) * np.cos(phi_j) 
            * np.sin((lambda_i - lambda_j) / 2)**2))  

        # Distance in km
        d[i, j] = R_E * delta_sigma
 
    
# =============================================================================
# GUROBI MODEL
# =============================================================================
model = Model('Network & Fleet')

# =============================================================================
# PARAMETERS
# =============================================================================
s       = [45, 70, 150, 20, 48]         #Seats
LF      = 0.8                           #Loadfactor
v       = [550, 820, 850, 350, 480]     #Speed [km/h]
BT      = [12, 12, 10, 9, 9]            #Blocktime [h]
TAT     = [25, 35, 45, 20, 25]          #Turnaround time [min]
TATADD  = [0, 0, 0, 20, 45]             #Addition charging time [min]
H       = 'EDDF'                        #Hub is Frankfurt 
g = {airport: 0 if airport == H else 1
    for airport in Airports}            #Binairy indicator 
LS      = {airport: airport_data[airport]['slots']
    for airport in Airports}            #Landing slots per airport
gammatransfer = 0.8                     #Yield multiplier
Rw      = {airport: airport_data[airport]['runway']
    for airport in Airports}            #Runway lenght per airport [m]
RwReq   = [1400, 1600, 1800, 750, 950]  #Runway lenght per aircraft [m]
Clease  = [15000, 34000, 80000, 10000, 16000] #Weekly aircraft lease cost [€]
Cop     = [300, 600, 1250, 90, 120]     #Fixed operating cost [€]
ctimeparam  = [750, 775, 1400, 750, 750] #Time cost parameter [€/h]
cfuelparam  = [1, 2, 3.75, 0, 0]        #Fuel cost parameter [gallon/km]
f       = 1.42                          #Fuel cost [€/gallon]
e       = 0.07                          #Energy price [€/kWh]
G       = [0, 0, 0, 2130, 8216]         #Battery capacity [kWh]
Range   = [1500, 3300, 6300, 400, 1000] #Range of aircraft [Km] 
alpha   = 0.7                           #Operating cost discount factor 

# =============================================================================
# FORMULAS
# =============================================================================
Yield = {(i, j): 5.9 * d[i, j]**(-0.76) + 0.043
    for i in Airports
    for j in Airports if i != j}        #Yield formula [€/RPK] (14)

Ctime = {(i, j, k): ctimeparam[k] * d[i, j] / v[k]
    for i in Airports
    for j in Airports if i != j
    for k in range(len(s))}             #Time cost [€] (16)

Cfuel = {(i, j, k): (cfuelparam[k] * f / 1.5) * d[i, j]
    for i in Airports
    for j in Airports if i != j
    for k in range(len(s))}             #Fuel cost [€] (17)

Cenergy = {(i, j, k): e * G[k] * d[i, j] / Range[k]
    for i in Airports
    for j in Airports if i != j
    for k in range(len(s))
    if G[k] > 0}                        #Energy cost [€] (18)

# =============================================================================
# SETS
# =============================================================================
N       = Airports                      #Set of airports 
K       = list(range(0, 5, 1))          #Set of aircrafts
Kkero   = [0, 1, 2]                     #Set of kerosene aircrafts
Kelec   = [3, 4]                        #Set of electric aircrafts
Rotation = [(H, a, H)
    for a in N if a != H]               #Hub spoke hub rotation
Rotation += [(H, a, b, H)
    for a in N if a != H
    for b in N if b != H and a != b]    #Triangular rotation  

R_index = range(len(Rotation))          #Numeric indices for rotations

R = {r: Rotation[r]
    for r in R_index}                   #Mapping between rotation indices and airport sequences


def get_path(r, i, j):                  #Path definition

    route = R[r]

    if i not in route or j not in route or i == j:
        return []

    # The hub occurs twice in a rotation
    start = 0 if i == H else route.index(i)
    end = len(route) - 1 if j == H else route.index(j)

    #The destination must occur after the origin
    if start >= end:
        return []

    return list(zip(route[start:end], route[start + 1:end + 1]))

# =============================================================================
# DECISION VARIABLES
# =============================================================================
#Direct passenger flow [pax/week]  (9)
x = {}
for i in N:
    for j in N:
        for r in R_index:
            if i != j and get_path(r, i, j):
                x[i, j, r] = model.addVar(vtype=GRB.INTEGER, 
                                          lb=0, 
                                          name=f"x_{i}_{j}_{r}")
        

#Transfer passenger flow into/from the hub [pax/week] (10) (11)           
win, wout = {}, {}
for r in R_index:
    for i in N:
        for j in N:
            if i != j and i != H and j != H:
                if get_path(r, i, H):
                    win[i, j, r] = model.addVar(vtype=GRB.INTEGER, lb=0, name=f"win_{i}_{j}_{r}")
                if get_path(r, H, j):
                    wout[i, j, r] = model.addVar(vtype=GRB.INTEGER, lb=0, name=f"wout_{i}_{j}_{r}")                

#Number of flights [flights/week] (12)
z = {}
for k in K:
    for r in R_index:
        z[k, r] = model.addVar(vtype=GRB.INTEGER, 
                              lb=0, 
                              name=f"z_{k}_{r}")
    
#Number of aircrafts (13)
AC = {}
for k in K:
    AC[k] = model.addVar(vtype=GRB.INTEGER, 
                          lb=0, 
                          name=f"AC_{k}")
    
model.update()


# =============================================================================
# REVENUE
# =============================================================================

Revenue = quicksum(Yield[i, j] * d[i, j] * (
        quicksum(x[i, j, r] for r in R_index if (i, j, r) in x)
        + gammatransfer * quicksum(win[i, j, r] for r in R_index if (i, j, r) in win))
    for i in N
    for j in N if i != j)

# =============================================================================
# COSTS
# =============================================================================
Costs = quicksum(
    Clease[k] * AC[k]
    +
    quicksum(z[k, r] * quicksum(
            Cenergy.get((a, b, k), 0)
            +
            (alpha + (1 - alpha) * g[a] * g[b])
            * (Cop[k] + Ctime[a, b, k] + Cfuel[a, b, k])
            for a, b in zip(R[r][:-1], R[r][1:]))
        for r in R_index)
    for k in K)

# =============================================================================
# OBJECTIVE FUNCTION (1)
# =============================================================================
obj = Revenue - Costs

model.setObjective(obj, GRB.MAXIMIZE)
model.update()

# =============================================================================
# CONSTRAINTS
# =============================================================================
#Demand constraint (2)      
for i in N:
    for j in N:
        model.addConstr(quicksum(x[i, j, r] for r in R_index if (i, j, r) in x) +
            quicksum(win[i, j, r] for r in R_index if (i, j, r) in win)
            <= q[i, j],
            name=f"2_Demand_{i}_{j}")

#Transfer balance constraint (3)               
for i in N:
    for j in N:
        if i != j and i != H and j != H:
            model.addConstr(
                quicksum(win[i, j, r] for r in R_index if (i, j, r) in win)
                == quicksum(wout[i, j, r] for r in R_index if (i, j, r) in wout),
                name=f"3_TransferBalance_{i}_{j}")

#Capacity constraint (4)
for r in R_index:
    for a, b in zip(R[r][:-1], R[r][1:]):
        direct = quicksum(
            x[i, j, r]
            for i in N
            for j in N
            if (i, j, r) in x
            and (a, b) in get_path(r, i, j))

        transfer_first = quicksum(
            win[i, j, r]                
            for i in N
            for j in N
            if (i, j, r) in win         
            and (a, b) in get_path(r, i, H))

        transfer_second = quicksum(
            wout[i, j,r]                
            for i in N
            for j in N
            if (i, j,r) in wout
            and (a, b) in get_path(r, H, j))

        capacity = LF * quicksum(
            s[k] * z[k, r]
            for k in K)

        model.addConstr(direct + transfer_first + transfer_second <= capacity,
                        name=f"4_Capacity_{r}_{a}_{b}")
        
#Aircraft Productivity (5a)
for k in Kkero:
    model.addConstr(quicksum( 
                    z[k, r] * (quicksum(d[a, b] / v[k]
                    for a, b in zip(R[r][:-1], R[r][1:]))
                    +
                    quicksum(TAT[k] / 60
                    for a in R[r] if a != H)
                    +
                    1.5 * TAT[k] / 60)
                    for r in R_index)
                    <= 7 * BT[k] * AC[k],
                    name=f"5a_Fleet_Kerosene_{k}")

#Aircraft Productivity (5b)
for k in Kelec:
    model.addConstr(quicksum(
                    z[k, r] * (quicksum(d[a, b] / v[k]
                    for a, b in zip(R[r][:-1], R[r][1:]))      
                    +
                    quicksum(TAT[k] / 60
                    for a in R[r] if a != H)                   
                    +
                    (TAT[k] + TATADD[k]) / 60)                 
                    for r in R_index)
                    <= 7 * BT[k] * AC[k],
                    name=f"5b_Fleet_Electric_{k}")    

#Aircraft range constraint (6a)
for k in Kkero:
    for r in R_index:
        for a, b in zip(R[r][:-1], R[r][1:]):
            model.addConstr(
                d[a, b] * z[k, r] <= Range[k] * z[k, r],
                name=f"6a_Range_Kerosene_{k}_{r}_{a}_{b}")
 
#Aircraft range constraint (6b)            
for k in Kelec:
    for r in R_index:
        model.addConstr(
            quicksum(d[a, b]
                    for a, b in zip(R[r][:-1], R[r][1:])) * z[k, r]
                    <= Range[k] * z[k, r],
                    name=f"6b_Range_Electric_{k}_{r}")
        
#Runway contraint (7)
for k in K:
    for r in R_index:
        for a in set(R[r]):
            model.addConstr(RwReq[k] * z[k, r] <= Rw[a] * z[k, r],
                            name=f"7_Runway_{k}_{r}_{a}")
            
#Airport slot constraint (8)
for b in N:
    if b != H:
        model.addConstr(
            quicksum(z[k, r]
                    for k in K
                    for r in R_index
                    if b in R[r])
                    <= LS[b],
                    name=f"8_Landing_Slots_{b}")
        
# =============================================================================
# SOLVE
# =============================================================================
model.update()
model.Params.TimeLimit = 3600
model.optimize()

status = model.status

if status == GRB.Status.UNBOUNDED:
    print('The model cannot be solved because it is unbounded')

elif status == GRB.Status.OPTIMAL:
    f_objective = model.objVal
    print('***** RESULTS ******')
    print('\nObjective Function Value: \t %g' % f_objective)

elif status != GRB.Status.INF_OR_UNBD and status != GRB.Status.INFEASIBLE:
    print('Optimization was stopped with status %d' % status)
    
    
# =============================================================================
# DISPLAY RESULTS
# =============================================================================
if model.SolCount > 0:

    print("\n" + "=" * 65)
    print("OPTIMIZATION RESULTS")
    print("=" * 65)

# 1. PROFIT
    print("\n1. PROFIT")

    print(f"Profit:   € {model.ObjVal:,.2f} per week")
    print(f"Revenue:  € {Revenue.getValue():,.2f} per week")
    print(f"Costs:    € {Costs.getValue():,.2f} per week")

    if model.Status == GRB.OPTIMAL:
        print("Solution status: Optimal")
    else:
        print(f"Solution status: Feasible solution (status {model.Status})")
        print(f"Best bound: € {model.ObjBound:,.2f}")

# 2. NETWORK AND FLIGHT FREQUENCY
    print("\n" + "=" * 65)
    print("2. NETWORK AND FLIGHT FREQUENCY")
    print("=" * 65)

    
    aircraft_names = {
        0: "Aircraft type 1",
        1: "Aircraft type 2",
        2: "Aircraft type 3",
        3: "Aircraft type 4",
        4: "Aircraft type 5"}

    network_results = []

    for k in K:
        for r in R_index:
            frequency = z[k, r].X
            if frequency > 0.0001:
                route = " -> ".join(R[r])
                network_results.append({
                    "Route": route,
                    "Aircraft type": aircraft_names[k],
                    "Frequency [flights/week]": round(frequency)})

    if network_results:
        network_df = pd.DataFrame(network_results)

        print(network_df.to_string(index=False))
    else:
        print("No flights are operated.")

# 3. FLEET COMPOSITION
    print("\n" + "=" * 65)
    print("3. FLEET COMPOSITION")
    print("=" * 65)

    fleet_results = []

    for k in K:
        fleet_results.append({
            "Aircraft type": aircraft_names[k],
            "Leased aircraft": round(AC[k].X)})

    fleet_df = pd.DataFrame(fleet_results)

    print(fleet_df.to_string(index=False))

    print(f"\nTotal leased aircraft: {sum(round(AC[k].X) for k in K)}")

# 4. LOAD FACTORS
    print("\n" + "=" * 65)
    print("4. LOAD FACTORS")
    print("=" * 65)

    load_factor_results = []

    for r in R_index:
        #Total number of available seats in this rotation
        available_seats = sum(
            s[k] * z[k, r].X
            for k in K)
        if available_seats > 0:
            for a, b in zip(R[r][:-1], R[r][1:]):
                # Direct passengers using this flight leg
                direct_pax = sum(
                    var.X
                    for (i, j, rr), var in x.items()
                    if rr == r
                    and (a, b) in get_path(r, i, j))

                #Transfer passengers using this leg in their first rotation
                transfer_first = sum(
                    var.X
                    for (i, j, rr), var in win.items()
                    if rr == r
                    and (a, b) in get_path(r, i, H))

                #Transfer passengers using this leg in their second rotation
                transfer_second = sum(
                    var.X
                    for (i, j, rr), var in wout.items()
                    if rr == r
                    and (a, b) in get_path(r, H, j))

                total_pax = direct_pax + transfer_first + transfer_second

                load_factor = total_pax / available_seats

                load_factor_results.append({
                    "Flight leg": f"{a} -> {b}",
                    "Rotation": " -> ".join(R[r]),
                    "Passengers": round(total_pax, 2),
                    "Available seats": round(available_seats, 2),
                    "Load factor [%]": round(load_factor * 100, 2)})

    if load_factor_results:
        load_factor_df = pd.DataFrame(load_factor_results)
        print(load_factor_df.to_string(index=False))
    else:
        print("No flights are operated.")

# 5. AIRCRAFT UTILISATION
    print("\n" + "=" * 65)
    print("5. AIRCRAFT UTILISATION")
    print("=" * 65)

    utilisation_results = []

    for k in K:
        total_used_hours = 0
        total_flight_hours = 0
        for r in R_index:

            #Actual flight time of the rotation
            flight_hours = sum(d[a, b] / v[k]
                               for a, b in zip(R[r][:-1], R[r][1:]))

            total_flight_hours += z[k, r].X * flight_hours

            #Turnaround and charging time
            if k in Kkero:
                turnaround_hours = (sum(TAT[k] / 60
                                        for a in R[r] if a != H)
                                    + 1.5 * TAT[k] / 60)
            else:
                turnaround_hours = (sum(TAT[k] / 60
                                        for a in R[r] if a != H)
                                    + (TAT[k] + TATADD[k]) / 60)

            #Total time per rotation
            rotation_hours = flight_hours + turnaround_hours

            total_used_hours += z[k, r].X * rotation_hours

        #Available hours per week for the entire fleet
        available_hours = 7 * BT[k] * AC[k].X

        #Utilisation percentage
        if available_hours > 0:
            utilisation = total_used_hours / available_hours * 100
        else:
            utilisation = 0

        #Average used hours per aircraft
        if AC[k].X > 0:
            hours_per_aircraft = total_used_hours / AC[k].X
        else:
            hours_per_aircraft = 0

        utilisation_results.append({
            "Aircraft type": aircraft_names[k],
            "Fleet size": round(AC[k].X),
            "Flight hours/week": round(total_flight_hours, 2),
            "Used hours/week": round(total_used_hours, 2),
            "Hours/aircraft/week": round(hours_per_aircraft, 2),
            "Available hours/week": round(available_hours, 2),
            "Utilisation [%]": round(utilisation, 2)})

    utilisation_df = pd.DataFrame(utilisation_results)

    print(utilisation_df.to_string(index=False))

    print("\n" + "=" * 65)
    print("END OF RESULTS")
    print("=" * 65)

else:
    print("\nNo feasible solution was found.")

    if model.Status == GRB.INFEASIBLE:
        print("The model is infeasible.")

    elif model.Status == GRB.UNBOUNDED:
        print("The model is unbounded.")

    else:
        print(f"Optimization stopped with status {model.Status}.")
        
        
# =============================================================================
# For the Results and Discussion section
# =============================================================================

for a in N:
    if a != H:
        print(a, round(d[H, a]), "km", round(2 * d[H, a]), "km return")
        
dist = d[H, 'EDDM']                                #Frankfurt to Munich [km]

for k in [0, 4]:                                   
    flight_time = 2 * dist / v[k]                  #Flying time of a return flight [h]

    if k in Kkero:
        hub_time = 1.5 * TAT[k] / 60               #Kerosene: turnaround at hub 50% longer [h]
    else:
        hub_time = (TAT[k] + TATADD[k]) / 60       #Electric: turnaround + charging [h]

    spoke_time = TAT[k] / 60                       #Turnaround at Munich [h]
    total_time = flight_time + spoke_time + hub_time

    block_time = 7 * BT[k]                         #Block time per week [h]
    flights = block_time / total_time              #Return flights per week
    seats = flights * s[k]                         #Seats offered per week

    print(f"Type {k+1}: flight {flight_time:.2f} h, ground {spoke_time + hub_time:.2f} h, "
          f"total {total_time:.2f} h per flight")
    print(f"        block time {block_time} h/week, {flights:.2f} flights/week, "
          f"{seats:.0f} seats/week")
      
        
        