# Assignment 1B
# Pip Busser 5253993, Fleur Cauwels 5316154, Maartje Vennegoor 5375894
# Group 35

from gurobipy import *
import openpyxl
from pathlib import Path
import numpy as np
import pandas as pd
from datetime import datetime, time, timedelta

#%%

# --- Importing the datafile ---
Fleur_folder = Path(r"C:\Users\fleur\OneDrive\Documents\Fleur\TU Delft\TIL\Airline Planning\Assignment 1\Problem 2 - Data")
Pip_folder = Path(r"/Users/pipbusser/Desktop/Studie/TU Delft/Airline")

folder = Pip_folder if Pip_folder.exists() else Fleur_folder
filename = "Group_35.xlsx"
filepath = folder / filename

# --- Load Excel file ---
wb = openpyxl.load_workbook(filepath, data_only=True)
ws_flights      = wb["Flights"]
ws_itineraries  = wb["Itineraries"]

# --- Read Excel sheets ---
df_flights = pd.DataFrame(ws_flights.values)
df_itineraries = pd.DataFrame(ws_itineraries.values)

df_flights.columns = df_flights.iloc[0]
df_flights = df_flights[1:].reset_index(drop=True)

df_itineraries.columns = df_itineraries.iloc[0]
df_itineraries = df_itineraries[1:].reset_index(drop=True)

# --- Add fictitious itinerary ---
f_row = {column: None for column in df_itineraries.columns}

f_row["Itinerary"] = "f"
f_row["Price [EUR]"] = 0

df_itineraries = pd.concat([pd.DataFrame([f_row]), df_itineraries],
                           ignore_index=True)

df_itineraries = df_itineraries.set_index("Itinerary")
df_flights = df_flights.set_index("Flight No.")

#---Time---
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

#%%

#---Model----
model = Model('Passenger Mix Flow')

#---Parameters---
O       = df_itineraries['Origin'].to_dict()        #Origin airports in p and r
A       = df_itineraries['Destination'].to_dict()   #Destination airports in p and r
fare    = df_itineraries['Price [EUR]'].to_dict()   #Price for itinerarie p and r
D       = df_itineraries['Demand'].to_dict()        #Daily unconstrained demand for itinerary 𝑝 
CAP_i   = df_flights['Capacity'].to_dict()          #Available seat capacity on flight leg 𝑖 

#---Sets---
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
    
#---Parameters based on Formula's---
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
            
#Recapture rate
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
            
#---Decision variable--- (4)
t = {}
for p in P:                                     
    for r in P_p[p]:
                t[p, r] = model.addVar(vtype=GRB.CONTINUOUS, 
                                          lb=0, 
                                          name=f"t_{p}_{r}")

model.update()

#%%
#---Objective function--- (1)

obj = quicksum((fare[p] - b[p, r] * fare[r]) * t[p, r]
               for p in P
               for r in P_p[p])

model.setObjective(obj, GRB.MINIMIZE)
model.update()

#%%
#---Constraints---

#---Capacity constraint--- (2)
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

#---Demand constraint--- (3)
for p in P:
    model.addConstr(quicksum(t[p, r]
                             for r in P_p[p])
                    <= D[p],
                    name=f"Demand_{p}")
    
    
#%%
# --- Solve ---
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
    
#%%
#---General results---

if model.status == GRB.OPTIMAL:

    print("\n========== GENERAL RESULTS ==========")
    print(f"Objective value (revenue loss): €{model.ObjVal:,.2f}")
    print(f"Number of flights: {len(L)}")
    print(f"Number of original itineraries: {len(P)}")
    print(f"Number of decision variables: {model.NumVars}")
    print(f"Number of constraints: {model.NumConstrs}")
    
if model.status == GRB.OPTIMAL:

    total_reallocated = sum(
        t[p, r].X
        for p in P
        for r in P_p[p]
    )

    total_original_demand = sum(D[p] for p in P)

    total_spilled = sum(
        t[p, 'f'].X
        for p in P
    )

    total_not_recaptured = sum(
        (1 - b[p, r]) * t[p, r].X
        for p in P
        for r in P_p[p]
    )

    total_lost = total_spilled + total_not_recaptured

    print("\n========== PASSENGER ALLOCATION ==========")
    print(f"Total original demand: {total_original_demand:,.2f}")
    print(f"Total passengers reallocated: {total_reallocated:,.2f}")
    print(f"Passengers directly spilled: {total_spilled:,.2f}")
    print(f"Passengers refusing alternatives: {total_not_recaptured:,.2f}")
    print(f"Total passengers lost: {total_lost:,.2f}")
    print(f"Total passengers retained: {total_original_demand - total_lost:,.2f}")
    
#---Passenger allocation per alternative---

if model.status == GRB.OPTIMAL:

    print("\n========== REALLOCATED PASSENGERS ==========")

    for p in P:
        for r in P_p[p]:
            if t[p, r].X > 0.0001:

                accepted = b[p, r] * t[p, r].X
                rejected = (1 - b[p, r]) * t[p, r].X

                print(
                    f"Original itinerary {p} -> Alternative {r}: "
                    f"Allocated = {t[p, r].X:.2f}, "
                    f"Accepted = {accepted:.2f}, "
                    f"Rejected = {rejected:.2f}, "
                    f"Recapture rate = {b[p, r]:.0%}"
                )
                
#---Flight capacity results---

if model.status == GRB.OPTIMAL:

    print("\n========== FLIGHT CAPACITY RESULTS ==========")

    for i in L:

        passengers_removed = sum(
            delta_ip[i, p] * t[p, r].X
            for p in P
            for r in P_p[p]
        )

        passengers_added = sum(
            delta_ip[i, r] * b[p, r] * t[p, r].X
            for p in P
            for r in P_p[p]
            if r != 'f'
        )

        final_demand = Q_i[i] - passengers_removed + passengers_added
        utilization = final_demand / CAP_i[i] * 100

        if Q_i[i] > CAP_i[i] or passengers_added > 0.0001:
            print(
                f"Flight {i}: "
                f"Initial demand = {Q_i[i]:.2f}, "
                f"Capacity = {CAP_i[i]}, "
                f"Removed = {passengers_removed:.2f}, "
                f"Added = {passengers_added:.2f}, "
                f"Final demand = {final_demand:.2f}, "
                f"Utilization = {utilization:.1f}%"
            )
            

    

