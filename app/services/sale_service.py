from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.sale import Sale
from app.models.sale_item import SaleItem
from app.models.stock_movement import StockMovement
from app.schemas.sale import SaleCreate
from app.services.stock_service import ProductNotFoundError


class InactiveProductError(Exception):
    pass


class InsufficientStockError(Exception):
    pass


def get_sale(db: Session, sale_id: int) -> Sale | None:
    return db.get(Sale, sale_id)


def create_sale(db: Session, payload: SaleCreate) -> Sale:
    quantities = {item.product_id: item.quantity for item in payload.items}
    statement = (
        select(Product)
        .where(Product.id.in_(list(quantities)))
        .order_by(Product.id)
        .with_for_update()
    )
    products = db.scalars(statement).all()

    found_ids = {product.id for product in products}
    for product_id in quantities:
        if product_id not in found_ids:
            raise ProductNotFoundError(product_id)

    for product in products:
        if not product.is_active:
            raise InactiveProductError(product.id)
        if product.stock < quantities[product.id]:
            raise InsufficientStockError(product.id)

    sale = Sale(status="completed")
    db.add(sale)
    db.flush()  # Asigna sale.id, que necesitan los movimientos.

    for product in products:
        quantity = quantities[product.id]
        previous_stock = product.stock
        product.stock -= quantity
        sale.items.append(
            SaleItem(
                product_id=product.id,
                product_name=product.name,
                quantity=quantity,
                unit_price=product.price,
            )
        )
        db.add(
            StockMovement(
                product_id=product.id,
                sale_id=sale.id,
                previous_stock=previous_stock,
                stock_change=-quantity,
                new_stock=product.stock,
                reason="sale",
            )
        )

    db.commit()
    db.refresh(sale)
    return sale
