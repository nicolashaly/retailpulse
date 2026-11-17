from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Identity, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class StockMovement(Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint("previous_stock >= 0", name="previous_stock_non_negative"),
        CheckConstraint("new_stock >= 0", name="new_stock_non_negative"),
        CheckConstraint("stock_change <> 0", name="stock_change_non_zero"),
        CheckConstraint(
            "new_stock = previous_stock + stock_change", name="stock_consistency"
        ),
        CheckConstraint(
            "reason IN ('sale', 'restock', 'return', 'adjustment')",
            name="valid_reason",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"))
    sale_id: Mapped[int | None] = mapped_column(
        ForeignKey("sales.id", ondelete="RESTRICT"), nullable=True
    )
    previous_stock: Mapped[int] = mapped_column(Integer, nullable=False)
    new_stock: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_change: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
