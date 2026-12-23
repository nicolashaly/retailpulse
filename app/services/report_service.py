from datetime import date

from sqlalchemy import BigInteger, Row, Select, cast, func, select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.sale import Sale
from app.models.sale_item import SaleItem

# Los días se cuentan en hora de Chile: una venta de las 23:00 no debe caer en el día
# siguiente por estar guardada en UTC.
sale_day = func.date(func.timezone("America/Santiago", Sale.created_at))
units = func.sum(SaleItem.quantity)
# BIGINT antes de multiplicar: INTEGER * INTEGER desborda pasado ~2.147 millones.
revenue = func.sum(cast(SaleItem.quantity, BigInteger) * SaleItem.unit_price)


def _completed_sales(statement: Select, date_from: date | None, date_to: date | None) -> Select:
    statement = statement.join(SaleItem.sale).where(Sale.status == "completed")
    if date_from is not None:
        statement = statement.where(sale_day >= date_from)
    if date_to is not None:
        statement = statement.where(sale_day <= date_to)
    return statement


def sales_by_day(db: Session, date_from: date | None, date_to: date | None) -> list[Row]:
    statement = select(
        sale_day.label("day"),
        func.count(func.distinct(Sale.id)).label("sales_count"),
        units.label("units"),
        revenue.label("revenue"),
    ).select_from(SaleItem)
    statement = _completed_sales(statement, date_from, date_to)
    return list(db.execute(statement.group_by(sale_day).order_by(sale_day)))


def sales_by_product(db: Session, date_from: date | None, date_to: date | None) -> list[Row]:
    # Agrupa por producto y muestra su nombre actual; el histórico de cada venta
    # sigue en sale_items.product_name.
    statement = (
        select(
            Product.id.label("product_id"),
            Product.sku,
            Product.name,
            units.label("units"),
            revenue.label("revenue"),
        )
        .select_from(SaleItem)
        .join(Product, Product.id == SaleItem.product_id)
    )
    statement = _completed_sales(statement, date_from, date_to)
    statement = statement.group_by(Product.id).order_by(revenue.desc(), Product.id)
    return list(db.execute(statement))
