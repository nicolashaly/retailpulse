from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/stock-movements", tags=["stock_movements"])


@router.post("/restock")
def restock_product() -> None:
    # TODO: definir RestockRequest con product_id y quantity > 0.
    # En UNA transacción:
    # - Obtener producto con bloqueo de fila (o UPDATE ... RETURNING seguro).
    # - Guardar previous_stock; aumentar stock.
    # - Registrar movimiento reason='restock' con new_stock/stock_change.
    # - Confirmar una sola vez con commit.
    raise HTTPException(status_code=501, detail="No implementado: reabastecimiento")
