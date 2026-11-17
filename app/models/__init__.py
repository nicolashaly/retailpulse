# Importar todos los modelos es importante para Alembic (Base.metadata).
from app.models.product import Product
from app.models.sale import Sale
from app.models.sale_item import SaleItem
from app.models.stock_movement import StockMovement

__all__ = ["Product", "Sale", "SaleItem", "StockMovement"]
