from pydantic import BaseModel, Field, field_validator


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

# TODO futuro: SaleRead con ítems, total calculado y fecha.

