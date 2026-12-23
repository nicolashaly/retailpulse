from fastapi import APIRouter, HTTPException, Query, status

from app.db.session import DbSession
from app.schemas.product import ProductCreate, ProductRead, ProductUpdate
from app.services.product_service import (
    DuplicateSKUError,
    create_product,
    get_product,
    list_products,
    update_product,
)

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=list[ProductRead])
def get_products(
    db: DbSession,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> list[ProductRead]:
    return list_products(db, offset=offset, limit=limit)


@router.get("/{product_id}", response_model=ProductRead)
def get_product_by_id(product_id: int, db: DbSession) -> ProductRead:
    product = get_product(db, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return product


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def post_product(payload: ProductCreate, db: DbSession) -> ProductRead:
    try:
        return create_product(db, payload)
    except DuplicateSKUError as exc:
        raise HTTPException(status_code=409, detail="El SKU ya existe") from exc


@router.patch("/{product_id}", response_model=ProductRead)
def patch_product(product_id: int, payload: ProductUpdate, db: DbSession) -> ProductRead:
    product = update_product(db, product_id, payload)
    if product is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return product
