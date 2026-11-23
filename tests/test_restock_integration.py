import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.stock_movement import StockMovement

pytestmark = pytest.mark.integration

RESTOCK_URL = "/api/v1/stock-movements/restock"


def make_product(db: Session, stock: int = 5) -> Product:
    product = Product(sku="TEST-RESTOCK-001", name="Producto de prueba", price=1990, stock=stock)
    db.add(product)
    db.flush()  # Asigna el id sin confirmar la transacción.
    return product


def count_movements(db: Session, product_id: int) -> int:
    statement = select(func.count()).where(StockMovement.product_id == product_id)
    return db.scalar(statement)


def test_restock_increases_stock_and_records_movement(
    client: TestClient, db_session: Session
) -> None:
    product = make_product(db_session, stock=5)

    response = client.post(RESTOCK_URL, json={"product_id": product.id, "quantity": 3})

    assert response.status_code == 201
    body = response.json()
    assert body["product_id"] == product.id
    assert body["sale_id"] is None
    assert body["reason"] == "restock"
    assert body["previous_stock"] == 5
    assert body["stock_change"] == 3
    assert body["new_stock"] == 8

    db_session.refresh(product)
    assert product.stock == 8
    assert count_movements(db_session, product.id) == 1


def test_restock_unknown_product_returns_404(client: TestClient, db_session: Session) -> None:
    missing_id = 999_999_999

    response = client.post(RESTOCK_URL, json={"product_id": missing_id, "quantity": 3})

    assert response.status_code == 404
    assert count_movements(db_session, missing_id) == 0


def test_restock_rejects_non_positive_quantity(client: TestClient, db_session: Session) -> None:
    product = make_product(db_session, stock=5)

    response = client.post(RESTOCK_URL, json={"product_id": product.id, "quantity": 0})

    assert response.status_code == 422
    db_session.refresh(product)
    assert product.stock == 5
    assert count_movements(db_session, product.id) == 0
