from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator


class SaleItemCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class SaleCreate(BaseModel):
    items: list[SaleItemCreate] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def reject_duplicate_products(cls, items: list[SaleItemCreate]) -> list[SaleItemCreate]:
        ids = [item.product_id for item in items]
        if len(ids) != len(set(ids)):
            raise ValueError("Cada product_id debe aparecer una sola vez; suma las cantidades en un ítem.")
        return items

class SaleItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    product_name: str
    quantity: int
    unit_price: int


class SaleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    created_at: datetime
    items: list[SaleItemRead]

    @computed_field
    @property
    def total(self) -> int:
        return sum(item.quantity * item.unit_price for item in self.items)
