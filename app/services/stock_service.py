from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.stock_movement import StockMovement
from app.schemas.stock_movement import RestockRequest


class ProductNotFoundError(Exception):
    pass


def restock_product(db: Session, payload: RestockRequest) -> StockMovement:
    statement = select(Product).where(Product.id == payload.product_id).with_for_update()
    product = db.scalar(statement)
    if product is None:
        raise ProductNotFoundError(payload.product_id)
