from fastapi import APIRouter, HTTPException, status

from app.db.session import DbSession
from app.schemas.sale import SaleCreate, SaleRead
from app.services.sale_service import (
    InactiveProductError,
    InsufficientStockError,
    create_sale,
    get_sale,
)
from app.services.stock_service import ProductNotFoundError

router = APIRouter(prefix="/sales", tags=["sales"])


@router.get("/{sale_id}", response_model=SaleRead)
def get_sale_by_id(sale_id: int, db: DbSession) -> SaleRead:
    sale = get_sale(db, sale_id)
    if sale is None:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    return sale


@router.post("", response_model=SaleRead, status_code=status.HTTP_201_CREATED)
def post_sale(payload: SaleCreate, db: DbSession) -> SaleRead:
    try:
        return create_sale(db, payload)
    except ProductNotFoundError as exc:
        raise HTTPException(
            status_code=404, detail=f"Producto {exc.args[0]} no encontrado"
        ) from exc
    except InactiveProductError as exc:
        raise HTTPException(status_code=409, detail=f"Producto {exc.args[0]} inactivo") from exc
    except InsufficientStockError as exc:
        raise HTTPException(
            status_code=409, detail=f"Stock insuficiente para el producto {exc.args[0]}"
        ) from exc
