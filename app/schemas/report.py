from datetime import date

from pydantic import BaseModel, ConfigDict


class DailySalesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    day: date
    sales_count: int
    units: int
    revenue: int


class ProductSalesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    sku: str
    name: str
    units: int
    revenue: int
