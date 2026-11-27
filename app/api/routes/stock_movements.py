from fastapi import APIRouter, HTTPException, status

from app.db.session import DbSession
from app.schemas.stock_movement import RestockRequest, StockMovementRead
from app.services.stock_service import ProductNotFoundError, restock_product

router = APIRouter(prefix="/stock-movements", tags=["stock_movements"])


@router.post("/restock", response_model=StockMovementRead, status_code=status.HTTP_201_CREATED)
def post_restock(payload: RestockRequest, db: DbSession) -> StockMovementRead:
    try:
        return restock_product(db, payload)
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Producto no encontrado") from exc
