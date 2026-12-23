from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    sku: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=150)
    price: int = Field(ge=0)
    # No permitimos asignar stock al crear: empezamos en 0 y las entradas
    # deberán quedar auditadas en stock_movements (funcionalidad pendiente).


class ProductUpdate(BaseModel):
    """Cambios parciales: solo se modifican los campos enviados.

    sku y stock no se pueden editar: el SKU identifica al producto y el stock
    solo cambia con movimientos auditados.
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=150)
    price: int | None = Field(default=None, ge=0)
    is_active: bool | None = None

    @field_validator("name", "price", "is_active")
    @classmethod
    def reject_null(cls, value: object) -> object:
        # Omitir un campo significa "no cambiarlo"; null no es un valor válido.
        if value is None:
            raise ValueError("No puede ser null; omite el campo para no cambiarlo.")
        return value


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    price: int
    stock: int
    is_active: bool
    created_at: datetime
