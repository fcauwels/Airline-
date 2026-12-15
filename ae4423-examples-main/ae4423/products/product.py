from dataclasses import dataclass


@dataclass
class Product:
    #: Product name
    name: str
    #: Profit per unit of product
    profit: float
    #: Units required of resource A for production
    resource_a: float
    #: Units required of resource B for production
    resource_b: float

    # Optional method useful for validation
    # See also https://docs.pydantic.dev/latest/ for a solution more robust than dataclasses
    def __post_init__(self):
        if self.profit <= 0:
            raise ValueError("Revenue must be positive.")
