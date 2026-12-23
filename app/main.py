from fastapi import FastAPI

from app.api.routes import health, products, reports, sales, stock_movements

app = FastAPI(
    title="RetailPulse API",
    description="API de inventario y ventas — proyecto de portafolio backend",
    version="0.1.0",
)

app.include_router(health.router, prefix="/api/v1")
app.include_router(products.router, prefix="/api/v1")
app.include_router(sales.router, prefix="/api/v1")
app.include_router(stock_movements.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
