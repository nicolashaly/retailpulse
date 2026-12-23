import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.product import Product

pytestmark = pytest.mark.integration

PRODUCTS_URL = "/api/v1/products"


def make_product(db: Session, sku: str, price: int, stock: int = 0) -> Product:
    product = Product(sku=sku, name=f"Producto {sku}", price=price, stock=stock)
    db.add(product)
    db.flush()
    return product


def test_patch_changes_only_the_fields_sent(client: TestClient, db_session: Session) -> None:
    product = make_product(db_session, sku="TEST-PATCH-001", price=1990, stock=5)

    response = client.patch(f"{PRODUCTS_URL}/{product.id}", json={"price": 2490})

    assert response.status_code == 200
    body = response.json()
    assert body["price"] == 2490
    assert body["name"] == "Producto TEST-PATCH-001"
    assert body["sku"] == "TEST-PATCH-001"
    assert body["stock"] == 5
    assert body["is_active"] is True


def test_patch_can_rename_and_deactivate(client: TestClient, db_session: Session) -> None:
    product = make_product(db_session, sku="TEST-PATCH-002", price=1990)

    response = client.patch(
        f"{PRODUCTS_URL}/{product.id}", json={"name": "Café molido 500 g", "is_active": False}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Café molido 500 g"
    assert response.json()["is_active"] is False


def test_patch_unknown_product_returns_404(client: TestClient) -> None:
    response = client.patch(f"{PRODUCTS_URL}/999999999", json={"price": 100})

    assert response.status_code == 404
    assert response.json()["detail"] == "Producto no encontrado"


def test_price_change_does_not_alter_past_sales(
    client: TestClient, db_session: Session
) -> None:
    product = make_product(db_session, sku="TEST-PATCH-003", price=1000, stock=5)
    sale = client.post("/api/v1/sales", json={"items": [{"product_id": product.id, "quantity": 2}]})

    client.patch(f"{PRODUCTS_URL}/{product.id}", json={"price": 5000, "name": "Nombre nuevo"})
    db_session.expire_all()  # El test y el cliente comparten sesión: forzar lectura desde la BD.
    response = client.get(f"/api/v1/sales/{sale.json()['id']}")

    item = response.json()["items"][0]
    assert item["unit_price"] == 1000
    assert item["product_name"] == "Producto TEST-PATCH-003"
    assert response.json()["total"] == 2000
