from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health() -> dict[str, str]:
    # Liveness: la API responde; NO es un chequeo de PostgreSQL.
    return {"status": "ok"}
