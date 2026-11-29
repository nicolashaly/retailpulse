import time
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import OperationalError

from app.db.session import SessionLocal, engine
from app.models.product import Product
from app.models.sale import Sale
from app.models.sale_item import SaleItem
from app.models.stock_movement import StockMovement
from app.schemas.sale import SaleCreate, SaleItemCreate
from app.schemas.stock_movement import RestockRequest
from app.services.sale_service import InsufficientStockError, create_sale
from app.services.stock_service import restock_product

pytestmark = pytest.mark.integration

INITIAL_STOCK = 5


def wait_until_blocked(timeout: float = 5.0) -> None:
    """Espera hasta que alguna conexión de esta base quede esperando un bloqueo."""
    query = text(
        "SELECT count(*) FROM pg_stat_activity "
        "WHERE datname = current_database() AND wait_event_type = 'Lock'"
    )
    deadline = time.monotonic() + timeout
    with engine.connect() as conn:
        # Sin AUTOCOMMIT, PostgreSQL congela pg_stat_activity durante toda la transacción.
        conn.execution_options(isolation_level="AUTOCOMMIT")
        while time.monotonic() < deadline:
            if conn.scalar(query):
                return
            time.sleep(0.05)
    raise AssertionError("Ninguna transacción quedó esperando el bloqueo")


def restock_in_new_session(product_id: int, quantity: int) -> StockMovement:
    """Transacción B: un reabastecimiento normal, con su propia sesión y conexión."""
    with SessionLocal() as db:
        return restock_product(db, RestockRequest(product_id=product_id, quantity=quantity))


def sell_in_new_session(product_id: int, quantity: int) -> Sale:
    """Transacción B: una venta normal, con su propia sesión y conexión."""
    payload = SaleCreate(items=[SaleItemCreate(product_id=product_id, quantity=quantity)])
    with SessionLocal() as db:
        return create_sale(db, payload)


@pytest.fixture
def committed_product_id() -> Generator[int, None, None]:
    """Producto confirmado en la base, visible para otras conexiones.

    Al terminar borra solo lo que creó el test: la base de desarrollo queda intacta.
    """
    try:
        with SessionLocal() as db:
            product = Product(
                sku="TEST-CONCURRENCY-001",
                name="Producto de concurrencia",
                price=1990,
                stock=INITIAL_STOCK,
            )
            db.add(product)
            db.commit()
            product_id = product.id
    except OperationalError:
        pytest.skip("PostgreSQL no disponible: docker compose up -d db && alembic upgrade head")

    yield product_id

    with SessionLocal() as db:
        sale_ids = list(
            db.scalars(select(SaleItem.sale_id).where(SaleItem.product_id == product_id))
        )
        db.execute(delete(StockMovement).where(StockMovement.product_id == product_id))
        db.execute(delete(SaleItem).where(SaleItem.sale_id.in_(sale_ids)))
        db.execute(delete(Sale).where(Sale.id.in_(sale_ids)))
        db.execute(delete(Product).where(Product.id == product_id))
        db.commit()


def test_concurrent_restock_does_not_lose_updates(committed_product_id: int) -> None:
    with ThreadPoolExecutor(max_workers=1) as executor:
        with SessionLocal() as db_a:
            # Transacción A: bloquea el producto y cambia el stock, pero aún no confirma.
            product = db_a.scalar(
                select(Product).where(Product.id == committed_product_id).with_for_update()
            )
            product.stock += 10
            db_a.flush()

            future = executor.submit(restock_in_new_session, committed_product_id, 3)
            wait_until_blocked()
            db_a.commit()

        movement = future.result(timeout=5)

    assert movement.previous_stock == INITIAL_STOCK + 10
    assert movement.new_stock == INITIAL_STOCK + 10 + 3
    with SessionLocal() as db:
        assert db.get(Product, committed_product_id).stock == INITIAL_STOCK + 10 + 3


def test_concurrent_sale_does_not_oversell(committed_product_id: int) -> None:
    with ThreadPoolExecutor(max_workers=1) as executor:
        with SessionLocal() as db_a:
            # Transacción A: bloquea el producto y se lleva todo el stock, pero aún no confirma.
            product = db_a.scalar(
                select(Product).where(Product.id == committed_product_id).with_for_update()
            )
            product.stock = 0
            db_a.flush()

            future = executor.submit(sell_in_new_session, committed_product_id, 1)
            wait_until_blocked()
            db_a.commit()

        with pytest.raises(InsufficientStockError):
            future.result(timeout=5)

    with SessionLocal() as db:
        assert db.get(Product, committed_product_id).stock == 0
        sold_items = db.scalar(
            select(func.count())
            .select_from(SaleItem)
            .where(SaleItem.product_id == committed_product_id)
        )
        assert sold_items == 0
