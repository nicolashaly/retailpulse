from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate


class DuplicateSKUError(Exception):
    pass


def list_products(db: Session, offset: int = 0, limit: int = 50) -> list[Product]:
    statement = select(Product).order_by(Product.id).offset(offset).limit(limit)
    return list(db.scalars(statement).all())


def get_product(db: Session, product_id: int) -> Product | None:
    return db.get(Product, product_id)


def create_product(db: Session, payload: ProductCreate) -> Product:
    product = Product(**payload.model_dump())
    db.add(product)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()  # La sesión debe limpiarse antes de reutilizarse.
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise DuplicateSKUError from exc
        raise
    db.refresh(product)
    return product


def update_product(db: Session, product_id: int, payload: ProductUpdate) -> Product | None:
    product = db.get(Product, product_id)
    if product is None:
        return None
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product
