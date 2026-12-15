# =============================================================================
# AE4423 – Airline Planning & Optimisation 2026/2027
# Assignment 1B.1 - Passenger Mixed Flow
# Pip Busser 5253993, Fleur Cauwels 5316154, Maartje Vennegoor 5375894
# Group 35
"'Numbers between () refer to the formula numbers in the report'"
# =============================================================================

from gurobipy import *
import openpyxl
from pathlib import Path
import numpy as np
import pandas as pd
from datetime import datetime, time, timedelta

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
# DECISION VARIABLES
# =============================================================================
#Number of passengers allocated [pax/day] (4)
t = {}
for p in P:                                     
    for r in P_p[p]:
                t[p, r] = model.addVar(vtype=GRB.CONTINUOUS, 
                                          lb=0, 
                                          name=f"t_{p}_{r}")

model.update()

# =============================================================================
# OBJECTIVE FUNCTION (1)
# =============================================================================
obj = quicksum((fare[p] - b[p, r] * fare[r]) * t[p, r]
               for p in P
               for r in P_p[p])

model.setObjective(obj, GRB.MINIMIZE)
model.update()

# =============================================================================
# CONSTRAINTS
# =============================================================================
#Capacity constraint (2)
for i in L:
    model.addConstr(quicksum(delta_ip[i, p] * t[p, r]
                             for p in P
                             for r in P_p[p])
        -
                    quicksum(delta_ip[i, r] * b[p, r] * t[p, r]
                             for p in P
                             for r in P_p[p]
                             if r != 'f')
                    >= Q_i[i] - CAP_i[i],
                    name=f"Capacity_{i}")

#Demand constraint (3)
for p in P:
    model.addConstr(quicksum(t[p, r]
                             for r in P_p[p])
                    <= D[p],
                    name=f"Demand_{p}")
    
# =============================================================================
# SOLVE
# =============================================================================
model.update()
model.Params.TimeLimit = 3600
model.optimize()

if model.Status == GRB.Status.OPTIMAL:

#General results
    objective_value = model.ObjVal
    number_flights = len(L)
    number_itineraries = len(P)
    number_variables = model.NumVars
    number_constraints = model.NumConstrs

    #Passenger results
    total_demand = sum(D[p] for p in P)

    direct_spilled = sum(t[p, 'f'].X for p in P)

    refused_passengers = sum((1 - b[p, r]) * t[p, r].X
                             for p in P
                             for r in P_p[p]
                             if r != 'f')

    total_spillage = direct_spilled + refused_passengers

    total_recaptured = sum(b[p, r] * t[p, r].X
                           for p in P
                           for r in P_p[p]
                           if r != 'f')

    total_remaining = total_demand - sum(t[p, r].X
                                         for p in P
                                         for r in P_p[p])

    total_served = total_remaining + total_recaptured

    spillage_percentage = total_spillage / total_demand * 100
    served_percentage = total_served / total_demand * 100

    #Flight capacity results
    total_capacity = sum(CAP_i[i] for i in L)

    total_used_seats = 0
    total_final_demand = {}

    for i in L:
        passengers_removed = sum(delta_ip[i, p] * t[p, r].X
                                 for p in P
                                 for r in P_p[p])

        passengers_added = sum(delta_ip[i, r] * b[p, r] * t[p, r].X
                               for p in P
                               for r in P_p[p]
                               if r != 'f')

        final_demand = Q_i[i] - passengers_removed + passengers_added

        total_final_demand[i] = final_demand
        total_used_seats += final_demand

    empty_seats = total_capacity - total_used_seats
    load_factor = total_used_seats / total_capacity * 100


# =============================================================================
# DISPLAY RESULTS
# =============================================================================

    print("\n" + "=" * 55)
    print("                 MODEL RESULTS")
    print("=" * 55)

# 1. MODEL OVERVIEW
    print("\n--- Model overview ---")
    print(f"Objective value (revenue loss):     €{objective_value:,.2f}")
    print(f"Number of flights:                  {number_flights}")
    print(f"Number of original itineraries:     {number_itineraries}")
    print(f"Number of decision variables:       {number_variables}")
    print(f"Number of constraints:              {number_constraints}")

# 2. PASSENGER RESULTS
    print("\n--- Passenger results ---")
    print(f"Total passenger demand:             {total_demand:,.2f}")
    print(f"Passengers remaining on original:   {total_remaining:,.2f}")
    print(f"Successfully recaptured:            {total_recaptured:,.2f}")
    print(f"Total passengers served:            {total_served:,.2f}")
    print(f"Directly spilled:                   {direct_spilled:,.2f}")
    print(f"Refusing alternatives:              {refused_passengers:,.2f}")
    print(f"Total spillage:                     {total_spillage:,.2f}")
    print(f"Spillage percentage:                {spillage_percentage:.2f}%")
    print(f"Demand served:                      {served_percentage:.2f}%")

# 3. FILGHT CAPACITY RESULTS
    print("\n--- Flight capacity results ---")
    print(f"Total flight capacity:              {total_capacity:,.2f}")
    print(f"Total occupied seats:               {total_used_seats:,.2f}")
    print(f"Total empty seats:                  {empty_seats:,.2f}")
    print(f"Overall load factor:                {load_factor:.2f}%")

# 4. PASSENGER BALANCE CHECK
    print("\n--- Passenger balance check ---")
    balance = total_demand - total_served - total_spillage
    print(f"Demand - served - spilled:          {balance:.6f}")

    print("\n" + "=" * 55)

elif model.Status == GRB.Status.UNBOUNDED:
    print("The model is unbounded.")

elif model.Status == GRB.Status.INFEASIBLE:
    print("The model is infeasible.")

else:
    print(f"Optimization stopped with status {model.Status}.")
    
# =============================================================================
# SAVE FULL LP RESULTS
# =============================================================================
full_lp_results = {"demand": total_demand,
                   "remaining": total_remaining,
                   "recaptured": total_recaptured,
                   "refused": refused_passengers,
                   "direct_spilled": direct_spilled,
                   "total_spillage": total_spillage}

    

