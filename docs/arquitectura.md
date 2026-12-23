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
- **sale_items**: líneas de venta, cantidad, y precio y nombre históricos.
- **stock_movements**: auditoría de cambios, anterior/nuevo y motivo.

## Decisiones

**Por qué el precio es INTEGER:** pesos chilenos sin fracción y cálculos exactos.
No usar FLOAT para representar dinero. Si se internacionaliza, evaluar minor
units por moneda o NUMERIC con reglas explícitas de redondeo.

**Por qué stock empieza en cero:** no queremos inventario positivo sin
movimiento de auditoría. Toda entrada de stock pasa por un reabastecimiento registrado.

**Por qué sale_items guarda unit_price y product_name:** el producto puede cambiar
de precio o de nombre, pero la venta histórica no debe cambiar. El total de la venta
se calcula a partir de los ítems y no se guarda, para no tener dos fuentes de verdad.

**Por qué sale_id puede ser NULL en movimientos:** un reabastecimiento no tiene
venta asociada.

**Por qué no usamos `create_all()`:** las migraciones de Alembic permiten
versionar cambios del esquema y hacer revisiones.

**Concurrencia:** comprobar stock antes de comprar NO es suficiente.
Reabastecimientos y ventas bloquean las filas de productos con `SELECT ... FOR UPDATE`
hasta el commit. Una venta bloquea todos sus productos en orden ascendente de `id`,
así dos ventas con los mismos productos no pueden caer en deadlock.
`tests/test_concurrency.py` comprueba el bloqueo con dos transacciones reales.

**Edición de productos:** `PATCH /api/v1/products/{id}` cambia solo los campos enviados
(nombre, precio, activo). El SKU no se edita porque identifica al producto, y el stock
tampoco: solo cambia con un movimiento registrado. Las ventas pasadas no cambian porque
cada ítem guarda su propio precio y nombre.

**Reportes:** se calculan con `GROUP BY` en PostgreSQL, no en Python, para no traer todas
las filas a la aplicación. Solo cuentan las ventas `completed`. `created_at` se guarda en
UTC y el día se calcula en hora de Chile (`America/Santiago`): una venta a las 23:00 en
Chile ya es el día siguiente en UTC. El reporte por producto muestra el nombre actual del
producto; el nombre histórico de cada venta sigue en `sale_items`.

**Pendiente de producción:** autenticación, autorización multiempresa,
idempotencia de ventas, monitoreo, límites de peticiones, auditoría de cambios,
seguridad de secretos y proceso real de devoluciones.
