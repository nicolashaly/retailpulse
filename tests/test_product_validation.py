import pytest
from pydantic import ValidationError

from app.schemas.product import ProductCreate


def test_product_valid() -> None:
    product = ProductCreate(sku="CREMA-236", name="Crema 236 ml", price=12990)
    assert product.price == 12990


@pytest.mark.parametrize("invalid_price", [-1, -100])
def test_negative_price_rejected(invalid_price: int) -> None:
    with pytest.raises(ValidationError):
        ProductCreate(sku="CREMA-236", name="Crema 236 ml", price=invalid_price)


def test_blank_sku_rejected() -> None:
    with pytest.raises(ValidationError):
        ProductCreate(sku="   ", name="Crema 236 ml", price=12990)


def test_initial_stock_cannot_be_set_by_client() -> None:
    # Por ahora el stock solo puede comenzar en cero; el control
    # de entradas requiere un registro auditable de movimientos.
    product = ProductCreate(sku="CREMA-236", name="Crema 236 ml", price=12990)
    assert "stock" not in product.model_fields_set
    with pytest.raises(ValidationError):
        ProductCreate(sku="CREMA-236", name="Crema 236 ml", price=12990, stock=10)
