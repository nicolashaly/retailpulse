import pytest
from pydantic import ValidationError

from app.schemas.sale import SaleCreate


def test_sale_with_distinct_products_is_valid() -> None:
    sale = SaleCreate(
        items=[
            {"product_id": 1, "quantity": 2},
            {"product_id": 2, "quantity": 1},
        ]
    )
    assert len(sale.items) == 2
    
def test_duplicate_product_rejected() -> None:
    with pytest.raises(ValidationError, match="una sola vez"):
        SaleCreate(
            items=[
                {"product_id": 1, "quantity": 2},
                {"product_id": 1, "quantity": 1},
            ]            
        )