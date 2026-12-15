# =============================================================================
# AE4423 – Airline Planning & Optimisation 2026/2027
# Assignment 1B.2 - Passenger Mixed Flow
# Pip Busser 5253993, Fleur Cauwels 5316154, Maartje Vennegoor 5375894
# Group 35
"'Numbers between () refer to the formula numbers in the report'"
"'Before running, delete the variables in the memory of 1B.1'"
# =============================================================================

from gurobipy import *
import openpyxl
from pathlib import Path
import numpy as np
import pandas as pd
from datetime import datetime, time, timedelta
import matplotlib.pyplot as plt

# =============================================================================
# IMPORTING THE DATA FILE
# =============================================================================
Fleur_folder = Path(r"C:\Users\fleur\OneDrive\Documents\Fleur\TU Delft\TIL\Airline Planning\Assignment 1\Problem 2 - Data")
Pip_folder = Path(r"/Users/pipbusser/Desktop/Studie/TU Delft/Airline")

folder = Pip_folder if Pip_folder.exists() else Fleur_folder
filename = "Group_35.xlsx"
filepath = folder / filename

# =============================================================================
# LOADING EXCEL FILE
# =============================================================================
wb = openpyxl.load_workbook(filepath, data_only=True)
ws_flights      = wb["Flights"]
ws_itineraries  = wb["Itineraries"]

# =============================================================================
# READ EXCEL SHEETS
# =============================================================================
df_flights = pd.DataFrame(ws_flights.values)
df_itineraries = pd.DataFrame(ws_itineraries.values)

df_flights.columns = df_flights.iloc[0]
df_flights = df_flights[1:].reset_index(drop=True)

df_itineraries.columns = df_itineraries.iloc[0]
df_itineraries = df_itineraries[1:].reset_index(drop=True)

# =============================================================================
# ADD FICTITIOUS ITINERARY
# =============================================================================
f_row = {column: None for column in df_itineraries.columns}
f_row["Itinerary"] = "f"
f_row["Price [EUR]"] = 0

df_itineraries = pd.concat([pd.DataFrame([f_row]), df_itineraries],
                           ignore_index=True)

df_itineraries = df_itineraries.set_index("Itinerary")
df_flights = df_flights.set_index("Flight No.")

# =============================================================================
# SET TIME
# =============================================================================
def to_hours(val) -> float:
    if isinstance(val, time):
        return val.hour + val.minute / 60.0 + val.second / 3600.0
    if isinstance(val, datetime):
        return val.hour + val.minute / 60.0 + val.second / 3600.0 + val.microsecond / 3_600_000_000.0
    if isinstance(val, timedelta):
        return val.total_seconds() / 3600.0
    if isinstance(val, str):
        parts = [float(p) for p in val.strip().split(":")]
        if len(parts) == 2:
            h, m = parts
            return h + m / 60.0
        if len(parts) == 3:
            h, m, s = parts
            return h + m / 60.0 + s / 3600.0
    raise TypeError(f"Onverwacht tijdformaat: {val!r} ({type(val)})")

# =============================================================================
# GUROBI MODEL
# =============================================================================
model = Model('Passenger Mix Flow')

# =============================================================================
# PARAMETERS
# =============================================================================
O       = df_itineraries['Origin'].to_dict()        #Origin airports in p and r
A       = df_itineraries['Destination'].to_dict()   #Destination airports in p and r
fare    = df_itineraries['Price [EUR]'].to_dict()   #Price for itinerarie p and r
D       = df_itineraries['Demand'].to_dict()        #Daily unconstrained demand for itinerary 𝑝 
CAP_i   = df_flights['Capacity'].to_dict()          #Available seat capacity on flight leg 𝑖 

# =============================================================================
# SETS
# =============================================================================
L = df_flights.index.tolist()                       #Set of all flight legs
P = [p for p in df_itineraries.index if p != 'f']   #Set of real itineraries
P_p = {}                                            #Set of alternatives including f
for p in P:
    alternatives = []
    for r in P:
        if (r != p and
            O[p] == O[r] and
            A[p] == A[r]):
            alternatives.append(r)
    P_p[p] = alternatives + ['f']
    
# =============================================================================
# FORMULAS
# =============================================================================
#Binary indicator equal to 1 if flight leg 𝑖 belongs to itinerary 𝑝, and 0 otherwise
delta_ip= {}                                        
for i in L:
    for p in P:
        flight_1 = df_itineraries.loc[p, "Flight 1"]
        flight_2 = df_itineraries.loc[p, "Flight 2"]
        delta_ip[i, p] = int(i == flight_1 or i == flight_2)
        
#Unconstrained demand per flight (5)
Q_i     = {}
for i in L:
    Q_i[i] = sum(delta_ip[i, p] * D[p] for p in P)
    
#Departure and Arrival time take the departure of first flight and arrival of last flight of itinerary
DEP     = {}                                        #Departure time [h]
ARR     = {}                                        #Departure time [h]
for p in P:
    flight_1 = df_itineraries.loc[p, "Flight 1"]
    flight_2 = df_itineraries.loc[p, "Flight 2"]

    dep_h = to_hours(df_flights.loc[flight_1, "Departure"])

    if pd.notna(flight_2):
        arr_h = to_hours(df_flights.loc[flight_2, "Ready"])
    else:
        arr_h = to_hours(df_flights.loc[flight_1, "Ready"])

    DEP[p] = dep_h
    ARR[p] = arr_h
        
#Total travel time per itinerary (6)
TT = {}
for p in P:
    TT[p] = ARR[p] - DEP[p]     

#Departure time difference (7)
DeltaDEP = {}
for p in P:
    for r in P_p[p]:
        if r != 'f':
            DeltaDEP[p, r] = abs(DEP[r] - DEP[p])

#Change in total travel time (8)
DeltaTT = {}
for p in P:
    for r in P_p[p]:
        if r != 'f':
            DeltaTT[p, r] = TT[r] - TT[p]
            
#Recapture rate (table 7)
b = {}
for p in P:
    for r in P_p[p]:
        if r == 'f':
            b[p, r] = 1.0
        else:
            b[p, r] = 0.90
            if 1 <= DeltaDEP[p, r] <= 3:
                b[p, r] -= 0.10
            elif DeltaDEP[p, r] > 3:
                b[p, r] -= 0.20
            if DeltaTT[p, r] > 2:
                b[p, r] -= 0.30
                

# =============================================================================
# RESTRICTED MASTER PROBLEM (RMP)
# =============================================================================
# =============================================================================
# CONSTRAINTS
# =============================================================================
#Constrains are the same but do not contain variables yet 
#Delta for fictitious itinerary
for i in L:
    delta_ip[i, 'f'] = 0

#Capacity constraint (2)
capacity_constr = {}

for i in L:
    capacity_constr[i] = model.addConstr(
        LinExpr() >= Q_i[i] - CAP_i[i],
        name=f"Capacity_{i}")

#Demand constraint (3)
demand_constr = {}
for p in P:
    demand_constr[p] = model.addConstr(
        LinExpr() <= D[p],
        name=f"Demand_{p}")

model.ModelSense = GRB.MINIMIZE
            
# =============================================================================
# DECISION VARIABLES
# =============================================================================
#Number of passengers allocated [pax/day] (4)
t = {}

def add_column(p, r):
    #Objective coefficient
    objective = fare[p] - b[p, r] * fare[r]

    #Coefficients in capacity constraints
    coefficients = [delta_ip[i, p] - b[p, r] * delta_ip[i, r]
                    for i in L]

    #Coefficient in demand constraint
    coefficients.append(1)

    #Corresponding constraints
    constraints = [capacity_constr[i] for i in L]
    constraints.append(demand_constr[p])

    #Create column
    column = Column(coefficients, constraints)

    #Add decision variable
    t[p, r] = model.addVar(lb=0,
                           vtype=GRB.CONTINUOUS,
                           obj=objective,
                           column=column,
                           name=f"t_{p}_{r}")
    
# =============================================================================
# INITIAL COLUMNS (9)
# =============================================================================
for p in P:
    add_column(p, 'f')

model.update()

#Number of columns before Column Generation
initial_columns = len(t)

print("Initial number of columns:", initial_columns)

# =============================================================================
# COLUMN GENERATION ALGORITHM
# =============================================================================
iteration = 0                               #First iteration   
epsilon = 1e-6                              #Epsilon 
model.Params.TimeLimit = 3600

iteration_objectives = []
columns_per_iteration = []
converged = False

# =============================================================================
# SOLVE RMP
# =============================================================================
while True:

    iteration += 1

    model.optimize()

    if model.Status != GRB.OPTIMAL:
        print("RMP did not find an optimal solution.")
        break

    iteration_objectives.append(model.ObjVal)
    columns_per_iteration.append(len(t))
    
    print(f"\nIteration: {iteration}")
    print(f"Objective value: €{model.ObjVal:,.2f}")

# =============================================================================
# RETRIEVE DUAL VARIABLES
# =============================================================================
    pi = {}                         #Dual variable capacity constraint (10)
    sigma = {}                      #Dual variable demand constraint (10)

    for i in L:
        pi[i] = capacity_constr[i].Pi

    for p in P:
        sigma[p] = demand_constr[p].Pi

# =============================================================================
# PRICING PROBLEM: CALCULATE REDUCED COSTS
# =============================================================================
    new_columns = []

    for p in P:
        for r in P_p[p]:

            #Skip columns already in the RMP
            if (p, r) in t:
                continue

            #Calculate reduced cost (11)
            reduced_cost = (fare[p] - b[p, r] * fare[r]
                            - sum(pi[i] * (delta_ip[i, p] - b[p, r] * delta_ip[i, r])
                                  for i in L)
                            - sigma[p])

            #Check if reduced cost is negative (12)
            if reduced_cost < -epsilon:
                new_columns.append((p, r, reduced_cost))

    #Check convergence
    if len(new_columns) == 0:
        print("\nNo more columns with negative reduced cost.")
        print("Column Generation has converged.")
        converged = True
        break

    #Add new columns
    print(f"Number of new columns: {len(new_columns)}")

    for p, r, rc in new_columns:
        add_column(p, r)

    model.update()


#Final number of columns
final_columns = len(t)

print("\n========== COLUMN GENERATION RESULTS ==========")
print(f"Initial number of columns: {initial_columns}")
print(f"Final number of columns: {final_columns}")
print(f"Total possible columns: {sum(len(P_p[p]) for p in P)}")
print(f"Number of iterations: {iteration}")

if model.Status == GRB.OPTIMAL and converged:

    #General results
    final_objective = model.ObjVal

    initial_columns = initial_columns
    final_columns = len(t)
    total_possible_columns = sum(len(P_p[p]) for p in P)
    number_of_iterations = iteration

    #Total spillage
    #Passenger allocation and spillage
    total_demand = sum(D[p] for p in P)

    #Directly spilled passengers
    direct_spilled = sum(t[p, 'f'].X
                         for p in P)

    #Passengers refusing alternative itineraries
    refused_passengers = sum((1 - b[p, r]) * t[p, r].X
                             for p in P
                             for r in P_p[p]
                             if r != 'f' and (p, r) in t)

    #Total spillage
    total_spilled = direct_spilled + refused_passengers

    #Successfully recaptured passengers
    total_recaptured = sum(b[p, r] * t[p, r].X
                           for p in P
                           for r in P_p[p]
                           if r != 'f' and (p, r) in t)

    #Passengers remaining on their original itinerary
    total_remaining = total_demand - sum(t[p, r].X
                                         for p in P
                                         for r in P_p[p]
                                         if (p, r) in t)

    #Total passengers served
    total_served = total_remaining + total_recaptured

    #Percentages
    spillage_percentage = total_spilled / total_demand * 100
    served_percentage = total_served / total_demand * 100
    #First 5 itineraries
    first5_itinerary_vars = {
        p: {
            r: t[p, r].X if (p, r) in t else 0
            for r in P_p[p]}
        for p in P[:5]}

    #Create DataFrame for Spyder
    first5_itinerary_df = pd.DataFrame([
        {   "Itinerary": p,
            "Alternative": r,
            "Decision variable": f"t[{p},{r}]",
            "Optimal value": value}
        for p, alternatives in first5_itinerary_vars.items()
        for r, value in alternatives.items()])

    #Only positive decision variables
    first5_itinerary_positive = first5_itinerary_df[
        first5_itinerary_df["Optimal value"] > epsilon
    ].copy()

    #First 5 flights dual 
    first5_flight_duals = {i: pi[i]
                           for i in L[:5]}

    first5_duals_df = pd.DataFrame([
        {   "Flight": i,
            "Dual variable": f"pi[{i}]",
            "Dual value": value}
        for i, value in first5_flight_duals.items()])

    #Primal dual check
    dual_objective = (sum((Q_i[i] - CAP_i[i]) * pi[i] for i in L)
                      + sum(D[p] * sigma[p] for p in P))

    primal_dual_difference = abs(final_objective - dual_objective)


# =============================================================================
# DISPLAY RESULTS
# =============================================================================
    print("\n" + "=" * 60)
    print("              COLUMN GENERATION RESULTS")
    print("=" * 60)

# 1. GENERAL RESULTS
    print("\n--- General results ---")
    print(f"Final objective value (revenue loss): €{final_objective:,.2f}")
    print(f"Total passenger demand:                {total_demand:,.2f}")

# 2. PASSENGER ALLOCATION AND SPILLAGE
    print("\n--- Passenger allocation and spillage ---")
    print(f"Passengers remaining on original:      {total_remaining:,.2f}")
    print(f"Successfully recaptured:               {total_recaptured:,.2f}")
    print(f"Total passengers served:               {total_served:,.2f}")
    print(f"Directly spilled:                      {direct_spilled:,.2f}")
    print(f"Refusing alternatives:                 {refused_passengers:,.2f}")
    print(f"Total passengers spilled:              {total_spilled:,.2f}")
    print(f"Spillage percentage:                   {spillage_percentage:.2f}%")
    print(f"Demand served:                         {served_percentage:.2f}%")

# 3. COLUMN GENERATION 
    print("\n--- Column Generation ---")
    print(f"Initial number of columns:             {initial_columns}")
    print(f"Final number of columns:               {final_columns}")
    print(f"Total possible columns:                {total_possible_columns}")
    print(f"Number of iterations:                  {number_of_iterations}")

# 4. FIRST 5 ITINERARIES
    print("\n--- First 5 itineraries: decision variables ---")
    print(first5_itinerary_df.to_string(index=False))

# 5. FIRST 5 FLIGHTS 
    print("\n--- First 5 flights: dual variables ---")
    print(first5_duals_df.to_string(index=False))

# 6. PRIMAL DUAL CHECK
    print("\n--- Primal-dual check ---")
    print(f"Primal objective (revenue loss):        €{final_objective:,.6f}")
    print(f"Dual objective:                         €{dual_objective:,.6f}")
    print(f"Difference:                             {primal_dual_difference:.10f}")

# 4. PASSENGER BALANCE CHECK
    print("\n--- Passenger balance check ---")
    passenger_balance = total_demand - total_served - total_spilled
    print(f"Demand - served - spilled:             {passenger_balance:.6f}")

    print("\n" + "=" * 60)
else:
    print("\nNo converged optimal solution was obtained.")
    print(f"Gurobi status: {model.Status}")
    print(f"Column Generation converged: {converged}")
    
# =============================================================================
# SAVE FULL COLUMN GENERATION RESULTS
# =============================================================================
cg_results = {"demand": total_demand,
              "remaining": total_remaining,
              "recaptured": total_recaptured,
              "refused": refused_passengers,
              "direct_spilled": direct_spilled,
              "total_spillage": total_spilled}



