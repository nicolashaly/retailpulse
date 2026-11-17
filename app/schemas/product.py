from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    sku: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=150)
    price: int = Field(ge=0)
    # No permitimos asignar stock al crear: empezamos en 0 y las entradas
    # deberán quedar auditadas en stock_movements (funcionalidad pendiente).


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    price: int
    stock: int
    is_active: bool
    created_at: datetime
