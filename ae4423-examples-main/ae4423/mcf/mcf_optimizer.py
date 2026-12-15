from gurobipy import Model, Var, GRB, quicksum

from ae4423.mcf.commodity import Commodity
from ae4423.mcf.graph import Graph
from ae4423.mcf.node import Node


class McfOptimizer:
    """Multi Commodity Flow Optimiser"""
    def __init__(self, graph: Graph, commodities: list[Commodity]):
        self.graph: Graph = graph
        self.commodities: list[Commodity] = commodities
        self.model: Model = Model("Multi-Commodity Flow Optimizer")
        self.flow: dict[tuple[int, Node, Node], Var] = {}

        self._add_decision_vars()
        self._add_constraints()
        # Validate the model via the gurobipy API
        self._validate_model()
        # Configure Gurobi to save logs in a log file and supress output to stdout
        self.model.params.LogFile = 'mcf_optimizer.log'
        self.model.params.OutputFlag = 0
        # Output the model LP file for manual inspection
        self.model.write('mcf_model.lp')

    def _add_decision_vars(self) -> None:
        for edge in self.graph.edges:
            # Since commodities do not have an identifier, simply use its position (k) in the input list
            for k, commodity in enumerate(self.commodities):
                var_id = k, edge.orig, edge.dest
                name = f"Flow({k},{edge.orig},{edge.dest})"
                # TODO Original example has CONTINUOUS, why?
                # Here, the objective function coefficients are directly passed as the `obj` optional param.
                # Therefore, there is no need for a call to `model.addObj()`.
                self.flow[var_id] = self.model.addVar(name=name, vtype=GRB.INTEGER, obj=edge.cost)

        # By default, Gurobi assumes a minimisation objective, but ensure this is the case.
        self.model.ModelSense = GRB.MINIMIZE

    def _add_constraints(self) -> None:
        self._add_balance_constraints()
        self._add_capacity_constraints()

    def _add_balance_constraints(self) -> None:
        for k, commodity in enumerate(self.commodities):
            for node in self.graph.nodes:
                outgoing = [self.flow[k, edge_out.orig, edge_out.dest] for edge_out in self.graph.get_edges_from(node)]
                incoming = [self.flow[k, edge_in.orig, edge_in.dest] for edge_in in self.graph.get_edges_to(node)]
                balance = quicksum(outgoing) - quicksum(incoming)
                constr_name = f"Balance({k},{node.node_id})"
                if node == commodity.orig:
                    self.model.addConstr(balance == commodity.quantity, name=constr_name)
                elif node == commodity.dest:
                    self.model.addConstr(balance == -commodity.quantity, name=constr_name)
                else:
                    self.model.addConstr(balance == 0, name=constr_name)

    def _add_capacity_constraints(self) -> None:
        for edge in self.graph.edges:
            flow_across = quicksum(self.flow[k, edge.orig, edge.dest] for k, _ in enumerate(self.commodities))
            constr_name = f"Capacity({edge.orig.node_id},{edge.dest.node_id})"
            self.model.addConstr(flow_across <= edge.capacity, name=constr_name)

    def _validate_model(self) -> None:
        self.model.update()
        assert self.model.NumVars == len(self.graph.edges) * len(self.commodities)
        num_balance_constr = len(self.commodities) * len(self.graph.nodes)
        num_capacity_constr = len(self.graph.edges)
        assert self.model.NumConstrs == num_balance_constr + num_capacity_constr

    def optimize(self) -> None:
        self.model.optimize()

    def check_model_status(self) -> None:
        status = self.model.status
        if status == GRB.Status.OPTIMAL:
            print("Optimal solution found.")
        elif status == GRB.Status.UNBOUNDED:
            print("Model is unbounded. "
                  "Objective can be infinitely increased or decreased without violating constraints.")
        elif status == GRB.Status.INFEASIBLE:
            # Compute Irreducible Infeasible Subsystem (IIS) to determine which subset of constraints is responsible
            #   for the model being infeasible. Can be time-consuming in large MILPs.
            self.model.computeIIS()
            for constr in self.model.getConstrs():
                if constr.IISConstr:
                    print(f"Constraint {constr.ConstrName} is in IIS.")
        else:
            print(f"Model status is {status}.")

    def print_model_results(self) -> None:
        if not self.model.status == GRB.Status.OPTIMAL:
            return
        # Print the values of each decision variable
        # for var in self.model.getVars():
        #     print(f"{var.VarName}={var.X}")
        # Print the total flow of commodities across each edge
        for edge in self.graph.edges:
            total_edge_flow = sum([self.flow[k, edge.orig, edge.dest].X for k, _ in enumerate(self.commodities)])
            if total_edge_flow > 0:
                print(f"TotalFlow({edge.orig},{edge.dest}): {total_edge_flow}")
        print(f"Optimal Objective Value = {self.model.ObjVal}")
