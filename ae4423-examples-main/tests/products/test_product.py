import pytest

from ae4423.products.product import Product


def test_init_product():
    _ = Product(name="test", profit=1, resource_a=2, resource_b=3)


def test_invalid_product():
    # Raises a ValueError when the profit is negative
    with pytest.raises(ValueError):
        _ = Product(name="test", profit=-2, resource_a=2, resource_b=3)
