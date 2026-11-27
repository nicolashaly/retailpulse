import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.stock_movement import StockMovement

pytestmark = pytest.mark.integration

SALES_URL = "/api/v1/sales"


def make_product(db: Session, sku: str, price: int, stock: int) -> Product:
    product = Product(sku=sku, name=f"Producto {sku}", price=price, stock=stock)
    db.add(product)
    db.flush()  # Asigna el id sin confirmar la transacción.
    return product


def test_sale_decreases_stock_and_records_items_and_movements(
    client: TestClient, db_session: Session
) -> None:
    coffee = make_product(db_session, sku="TEST-SALE-001", price=1990, stock=10)
    tea = make_product(db_session, sku="TEST-SALE-002", price=4500, stock=2)

    response = client.post(
        SALES_URL,
        json={
            "items": [
                {"product_id": coffee.id, "quantity": 3},
                {"product_id": tea.id, "quantity": 1},
            ]
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "completed"
    assert body["total"] == 3 * 1990 + 1 * 4500

    items = {item["product_id"]: item for item in body["items"]}
    assert items[coffee.id]["product_name"] == coffee.name
    assert items[coffee.id]["quantity"] == 3
    assert items[coffee.id]["unit_price"] == 1990
    assert items[tea.id]["quantity"] == 1
    assert items[tea.id]["unit_price"] == 4500

    db_session.refresh(coffee)
    db_session.refresh(tea)
    assert coffee.stock == 7
    assert tea.stock == 1

    statement = select(StockMovement).where(StockMovement.sale_id == body["id"])
    movements = db_session.scalars(statement).all()
    assert len(movements) == 2
    assert {movement.reason for movement in movements} == {"sale"}
    assert {movement.stock_change for movement in movements} == {-3, -1}