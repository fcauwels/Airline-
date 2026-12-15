from typing import List, Dict

from gurobipy import Model, GRB, Var, quicksum

from ae4423.products.product import Product


class ProductOptimizer:
    #: Maximum amount of units of resource A
    _MAX_A: int = 8
    #: Maximum amount of units of resource B
    _MAX_B: int = 12

    def __init__(self, products: List[Product]):
        self._products: List[Product] = products
        self._vars: Dict[str, Var] = {}

        self.model: Model = Model("ProductsOptimiser")
        self._add_decision_vars()
        self._add_objective()
        self._add_constraints()
        self.model.update()

    def _add_decision_vars(self):
        for product in self._products:
            self._vars[product.name] = self.model.addVar(name=product.name, vtype=GRB.INTEGER)

    def _add_objective(self):
        profit_expr_terms = [self._vars[product.name] * product.profit for product in self._products]
        # Read https://docs.gurobi.com/projects/optimizer/en/current/reference/python/func_global.html#quicksum
        profit = quicksum(profit_expr_terms)
        self.model.setObjective(profit, GRB.MAXIMIZE)

    def _add_constraints(self):
        resource_a_terms = [self._vars[product.name] * product.resource_a for product in self._products]
        resource_b_terms = [self._vars[product.name] * product.resource_b for product in self._products]
        resource_a_expr = quicksum(resource_a_terms) <= self._MAX_A
        resource_b_expr = quicksum(resource_b_terms) <= self._MAX_B
        self.model.addConstr(resource_a_expr, name="Resource A")
        self.model.addConstr(resource_b_expr, name="Resource B")

    def optimize(self):
        self.model.optimize()
