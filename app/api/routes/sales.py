from fastapi import APIRouter, HTTPException

from app.schemas.sale import SaleCreate

router = APIRouter(prefix="/sales", tags=["sales"])


@router.post("")
def create_sale(payload: SaleCreate) -> None:
    # TODO: implementar lógica atómica con SQLAlchemy.
    # 1. Bloquear filas de productos o descontar con UPDATE condicional.
    # 2. Verificar stock.
    # 3. Insertar sales y sale_items (capturar unit_price histórico).
    # 4. Actualizar products.stock + registrar stock_movements.
    # 5. COMMIT al finalizar; ROLLBACK ante cualquier fallo.
    # IMPORTANTE: nunca hacer commits por separado por cada ítem.
    raise HTTPException(status_code=501, detail="No implementado: venta transaccional")
