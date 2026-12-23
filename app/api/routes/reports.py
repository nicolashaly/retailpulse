from datetime import date

from fastapi import APIRouter

from app.db.session import DbSession
from app.schemas.report import DailySalesRead, ProductSalesRead
from app.services.report_service import sales_by_day, sales_by_product

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/sales-by-day", response_model=list[DailySalesRead])
def get_sales_by_day(
    db: DbSession, date_from: date | None = None, date_to: date | None = None
) -> list[DailySalesRead]:
    """Ventas completadas por día (hora de Chile). Fechas inclusivas, formato AAAA-MM-DD."""
    return sales_by_day(db, date_from, date_to)


@router.get("/sales-by-product", response_model=list[ProductSalesRead])
def get_sales_by_product(
    db: DbSession, date_from: date | None = None, date_to: date | None = None
) -> list[ProductSalesRead]:
    """Unidades e ingresos por producto, de mayor a menor ingreso. Fechas inclusivas."""
    return sales_by_product(db, date_from, date_to)
