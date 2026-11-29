import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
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

def count_movements(db: Session, product_id: int) -> int:
    statement = select(func.count()).where(StockMovement.product_id == product_id)
    return db.scalar(statement)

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

def test_sale_unknown_product_returns_404(client: TestClient, db_session: Session) -> None:
    product = make_product(db_session, sku="TEST-SALE-001", price=1990, stock=10)
    missing_id = 999_999_999

    response = client.post(
        SALES_URL,
        json={
            "items": [
                {"product_id": product.id, "quantity": 1},
                {"product_id": missing_id, "quantity": 1},
            ]
        },
    )

    assert response.status_code == 404
    assert str(missing_id) in response.json()["detail"]
    db_session.refresh(product)
    assert product.stock == 10
    assert count_movements(db_session, product.id) == 0


def test_sale_insufficient_stock_returns_409(client: TestClient, db_session: Session) -> None:
    coffee = make_product(db_session, sku="TEST-SALE-001", price=1990, stock=10)
    tea = make_product(db_session, sku="TEST-SALE-002", price=4500, stock=2)

    response = client.post(
        SALES_URL,
        json={
            "items": [
                {"product_id": coffee.id, "quantity": 3},
                {"product_id": tea.id, "quantity": 5},
            ]
        },
    )

    assert response.status_code == 409
    assert str(tea.id) in response.json()["detail"]
    db_session.refresh(coffee)
    db_session.refresh(tea)
    assert coffee.stock == 10
    assert tea.stock == 2
    assert count_movements(db_session, coffee.id) == 0
    assert count_movements(db_session, tea.id) == 0


def test_sale_inactive_product_returns_409(client: TestClient, db_session: Session) -> None:
    coffee = make_product(db_session, sku="TEST-SALE-001", price=1990, stock=10)
    tea = make_product(db_session, sku="TEST-SALE-002", price=4500, stock=10)
    tea.is_active = False
    db_session.flush()

    response = client.post(
        SALES_URL,
        json={
            "items": [
                {"product_id": coffee.id, "quantity": 1},
                {"product_id": tea.id, "quantity": 1},
            ]
        },
    )

    assert response.status_code == 409
    assert str(tea.id) in response.json()["detail"]
    db_session.refresh(coffee)
    db_session.refresh(tea)
    assert coffee.stock == 10
    assert tea.stock == 10
    assert count_movements(db_session, coffee.id) == 0
    assert count_movements(db_session, tea.id) == 0


def test_get_sale_returns_created_sale(client: TestClient, db_session: Session) -> None:
    coffee = make_product(db_session, sku="TEST-SALE-001", price=1990, stock=10)
    created = client.post(
        SALES_URL, json={"items": [{"product_id": coffee.id, "quantity": 2}]}
    ).json()

    db_session.expire_all()
    response = client.get(f"{SALES_URL}/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_sale_unknown_id_returns_404(client: TestClient) -> None:
    response = client.get(f"{SALES_URL}/999999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Venta no encontrada"


def test_get_sale_keeps_historical_price_and_name(
    client: TestClient, db_session: Session
) -> None:
    coffee = make_product(db_session, sku="TEST-SALE-001", price=1990, stock=10)
    created = client.post(
        SALES_URL, json={"items": [{"product_id": coffee.id, "quantity": 2}]}
    ).json()

    coffee.price = 2490
    coffee.name = "Café renombrado"
    db_session.flush()
    db_session.expire_all()  # Obliga a releer desde la base, como una petición nueva.

    response = client.get(f"{SALES_URL}/{created['id']}")

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["unit_price"] == 1990
    assert item["product_name"] == "Producto TEST-SALE-001"
