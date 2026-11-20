from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RestockRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)

    
class StockMovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    sale_id: int | None
    previous_stock: int
    new_stock: int
    stock_change:int
    reason: str
    created_at: datetime