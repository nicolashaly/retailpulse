# Arquitectura de RetailPulse

## Recorrido de una petición

1. **Cliente HTTP** envía `POST /api/v1/products`.
2. **Ruta FastAPI** en `app/api/routes/products.py` recibe el JSON.
3. **Pydantic** en `app/schemas/product.py` valida formato y tipos.
4. **Depends(get_db)** entrega una sesión SQLAlchemy para esta petición.
5. **Servicio** en `app/services/product_service.py` ejecuta lógica y consultas.
6. **Modelo ORM** `app/models/product.py` mapea objetos Python a filas PostgreSQL.
7. **PostgreSQL** aplica restricciones `UNIQUE`, `CHECK`, claves foráneas, etc.
8. **Pydantic ProductRead** transforma el resultado a JSON documentado.

## Cuatro tablas

```mermaid
erDiagram
    PRODUCTS ||--o{ SALE_ITEMS : includes
    SALES ||--|{ SALE_ITEMS : contains
    PRODUCTS ||--o{ STOCK_MOVEMENTS : tracks
    SALES o|--o{ STOCK_MOVEMENTS : causes
```

- **products**: precio actual y stock actual.
- **sales**: operación y estado.
- **sale_items**: líneas de venta, cantidad y precio histórico.
- **stock_movements**: auditoría de cambios, anterior/nuevo y motivo.

## Decisiones

**Por qué el precio es INTEGER:** pesos chilenos sin fracción y cálculos exactos.
No usar FLOAT para representar dinero. Si se internacionaliza, evaluar minor
units por moneda o NUMERIC con reglas explícitas de redondeo.

**Por qué stock empieza en cero:** no queremos inventario positivo sin
movimiento de auditoría. Toda entrada de stock pasa por un reabastecimiento registrado.

**Por qué sale_items guarda unit_price:** el producto puede cambiar de precio,
pero la venta histórica no debe cambiar.

**Por qué sale_id puede ser NULL en movimientos:** un reabastecimiento no tiene
venta asociada.

**Por qué no usamos `create_all()`:** las migraciones de Alembic permiten
versionar cambios del esquema y hacer revisiones.

**Concurrencia:** comprobar stock antes de comprar NO es suficiente.
Usaremos bloqueo de fila (p. ej. SELECT FOR UPDATE) o UPDATE condicional.

**Pendiente de producción:** autenticación, autorización multiempresa,
idempotencia de ventas, monitoreo, límites de peticiones, auditoría de cambios,
seguridad de secretos, pruebas de integración y proceso real de devoluciones.
