# Simple example for maximum profit of two products X and Y
from gurobipy import Model, GRB


def main():
    # Create Gurobi model
    model = Model("XYProducts")

    # Add decision variables
    var_x = model.addVar(name="x", vtype=GRB.INTEGER, lb=0)
    var_y = model.addVar(name="y", vtype=GRB.INTEGER, lb=0)

    # Define the objective function
    # Producing each product X has a profit of 3 units, and each Y has a profit of 5
    profit_expr = 3 * var_x + 5 * var_y
    model.setObjective(profit_expr, GRB.MAXIMIZE)

    # Add resource constraints
    # Each X and Y products requires 1 and 2 units of resource A, respectively
    # Each X and Y products requires 3 and 2 units of resource B, respectively
    # There is a maximum of 8 and 12 units of resources A and B, respectively
    resource_a_expr = var_x + 2 * var_y <= 8
    resource_b_expr = 3 * var_x + 2 * var_y <= 12
    model.addConstr(resource_a_expr, name="Resource A")
    model.addConstr(resource_b_expr, name="Resource B")

    # Solve the model
    model.optimize()
    # Gurobi output is written to terminal

    # Print results if model has found an optimal solution
    if model.status == GRB.OPTIMAL:
        print(f"Optimal value: {model.objVal}")
        print(f"Var X = {var_x.X} Var Y = {var_y.X}")
    else:
        print("No optimal solution found")


# See https://stackoverflow.com/questions/419163/what-does-if-name-main-do
#   1. Prevents accidentally running the script if importing this module
#   2. Ensures the whole file is read before main() is executed
if __name__ == '__main__':
    main()
