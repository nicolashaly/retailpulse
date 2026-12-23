from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.sale import Sale
from app.models.sale_item import SaleItem

pytestmark = pytest.mark.integration

# Fechas del año 2000 para no mezclarse con ventas reales de la base de desarrollo.
RANGE = {"date_from": "2000-01-01", "date_to": "2000-01-02"}


def make_product(db: Session, sku: str, price: int) -> Product:
    product = Product(sku=sku, name=f"Producto {sku}", price=price)
    db.add(product)
    db.flush()
    return product


def make_sale(
    db: Session, created_at: datetime, items: list[tuple[Product, int]], status: str = "completed"
) -> None:
    sale = Sale(status=status, created_at=created_at)
    sale.items = [
        SaleItem(product_id=p.id, product_name=p.name, quantity=q, unit_price=p.price)
        for p, q in items
    ]
    db.add(sale)
    db.flush()


@pytest.fixture
def products(db_session: Session) -> tuple[Product, Product]:
    coffee = make_product(db_session, sku="TEST-REPORT-001", price=1000)
    tea = make_product(db_session, sku="TEST-REPORT-002", price=500)
    make_sale(db_session, datetime(2000, 1, 1, 15, tzinfo=UTC), [(coffee, 2), (tea, 1)])
    # 02:00 UTC del 2 de enero = 23:00 del 1 de enero en Chile (verano, UTC-3).
    make_sale(db_session, datetime(2000, 1, 2, 2, tzinfo=UTC), [(coffee, 1)])
    make_sale(db_session, datetime(2000, 1, 2, 15, tzinfo=UTC), [(tea, 4)])
    make_sale(db_session, datetime(2000, 1, 1, 16, tzinfo=UTC), [(coffee, 10)], status="cancelled")
    return coffee, tea


def test_sales_by_day_groups_completed_sales_by_chile_day(
    client: TestClient, products: tuple[Product, Product]
) -> None:
    response = client.get("/api/v1/reports/sales-by-day", params=RANGE)

    assert response.status_code == 200
    assert response.json() == [
        {"day": "2000-01-01", "sales_count": 2, "units": 4, "revenue": 3500},
        {"day": "2000-01-02", "sales_count": 1, "units": 4, "revenue": 2000},
    ]


def test_sales_by_product_orders_by_revenue(
    client: TestClient, products: tuple[Product, Product]
) -> None:
    coffee, tea = products

    response = client.get("/api/v1/reports/sales-by-product", params=RANGE)

    assert response.status_code == 200
    assert response.json() == [
        {"product_id": coffee.id, "sku": coffee.sku, "name": coffee.name, "units": 3, "revenue": 3000},
        {"product_id": tea.id, "sku": tea.sku, "name": tea.name, "units": 5, "revenue": 2500},
    ]


def test_reports_respect_the_date_range(
    client: TestClient, products: tuple[Product, Product]
) -> None:
    _, tea = products
    only_second_day = {"date_from": "2000-01-02", "date_to": "2000-01-02"}

    by_day = client.get("/api/v1/reports/sales-by-day", params=only_second_day).json()
    by_product = client.get("/api/v1/reports/sales-by-product", params=only_second_day).json()

    assert [row["day"] for row in by_day] == ["2000-01-02"]
    assert [(row["product_id"], row["units"]) for row in by_product] == [(tea.id, 4)]


def test_revenue_above_integer_limit_does_not_break_report(
    client: TestClient, db_session: Session
) -> None:
    # 1.000 x $3.000.000 = 3.000 millones: más que el máximo de un INTEGER de PostgreSQL.
    tv = make_product(db_session, sku="TEST-REPORT-003", price=3_000_000)
    make_sale(db_session, datetime(2000, 1, 1, 15, tzinfo=UTC), [(tv, 1000)])

    response = client.get("/api/v1/reports/sales-by-product", params=RANGE)

    assert response.status_code == 200
    assert response.json()[0]["revenue"] == 3_000_000_000
