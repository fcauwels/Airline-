from ae4423.products.product import Product
from ae4423.products.product_optimizer import ProductOptimizer


def main():
    product_x = Product(name="X", profit=3, resource_a=1, resource_b=3)
    product_y = Product(name="Y", profit=5, resource_a=2, resource_b=2)
    products = [product_x, product_y]
    optimiser = ProductOptimizer(products)
    optimiser.optimize()

    # Print results
    profit = optimiser.model.ObjVal
    x, y = [optimiser.model.getVarByName(name) for name in ["X", "Y"]]
    print(f"Optimal solution found: X={x.X}, Y={y.X}, Profit={profit}")


if __name__ == "__main__":
    main()