from gurobipy import GRB
from pytest import fixture

from ae4423.products.product import Product
from ae4423.products.product_optimizer import ProductOptimizer


@fixture()
def product_optimizer():
    """Fixture for product optimizer with a few test products"""
    product_x = Product(name="X", profit=3, resource_a=1, resource_b=3)
    product_y = Product(name="Y", profit=5, resource_a=2, resource_b=2)
    products = [product_x, product_y]
    return ProductOptimizer(products)


def test_init(product_optimizer):
    # Ensure number of decision variables matches the number of products
    assert product_optimizer.model.NumVars == 2
    # Ensure the model has a maximization objective
    assert product_optimizer.model.ModelSense == GRB.MAXIMIZE
    # Ensure the number of constraints matches the number of resource types
    assert product_optimizer.model.NumConstrs == 2


def test_optimize(product_optimizer):
    product_optimizer.optimize()
    x, y = [product_optimizer.model.getVarByName(name).X for name in ['X', 'Y']]
    assert x == 2
    assert y == 3
