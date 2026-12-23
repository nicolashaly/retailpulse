# RetailPulse API

API REST de inventario y ventas para una tienda: registra productos, controla el stock y guarda cada venta con su detalle. Es un proyecto de backend: el foco está en las reglas de negocio, la base de datos y que el stock no se descuadre cuando llegan varias ventas al mismo tiempo. Se usa desde la documentación interactiva de Swagger.

![Endpoints de RetailPulse en Swagger: health, products, sales y stock_movements](docs/img/swagger-endpoints.png)

## Qué muestra este proyecto

- **API REST** con FastAPI, organizada en capas: rutas, validación (Pydantic), servicios con la lógica de negocio y modelos de base de datos (SQLAlchemy).
- **Ventas todo o nada**: si un producto no existe, está inactivo o no tiene stock suficiente, la venta se rechaza completa y no se guarda nada.
- **Concurrencia controlada**: ventas y reabastecimientos bloquean las filas de producto (`SELECT ... FOR UPDATE`) hasta confirmar. Dos ventas simultáneas no pueden vender el mismo stock, y como bloquean en el mismo orden, no quedan esperándose entre sí (deadlock).
- **Historial de inventario**: el stock parte en cero y solo cambia con un movimiento registrado (anterior, nuevo y motivo).
- **Ventas que no cambian con el tiempo**: cada ítem guarda el precio y el nombre del producto al momento de la venta. Si después se edita el producto, las ventas pasadas siguen iguales.
- **Reportes con SQL agregado**: ventas por día y por producto con `GROUP BY` en PostgreSQL. Los días se cuentan en hora de Chile y solo suman las ventas completadas.
- **Dinero en enteros** (pesos chilenos), sin `FLOAT`, para que los cálculos sean exactos.
- **PostgreSQL con migraciones** versionadas en Alembic y restricciones en la base (`UNIQUE`, `CHECK`, claves foráneas).
- **Errores HTTP claros**: 404 si algo no existe, 409 por SKU repetido o falta de stock, 422 por datos inválidos.
- **Pruebas automatizadas** con pytest: unitarias, de integración contra PostgreSQL y de concurrencia con dos transacciones reales en paralelo.
- **CI con GitHub Actions**: en cada cambio levanta PostgreSQL, aplica las migraciones, corre el lint (Ruff) y todas las pruebas.
- **Configuración segura**: la contraseña de la base va en un archivo `.env` que no se sube al repositorio; sin ella, la app no arranca.

## Tecnologías

Python 3.12 · FastAPI · SQLAlchemy 2 · PostgreSQL 17 · Alembic · Pydantic · pytest · Ruff · Docker · GitHub Actions

## Cómo probarlo

Necesitas Docker instalado.

1. Copia `.env.example` como `.env` y cambia `cambia-esta-clave` por una contraseña propia, la misma en `POSTGRES_PASSWORD` y en `DATABASE_URL`.
2. Levanta la API y la base de datos (las tablas se crean solas al arrancar):

   ```
   docker compose --profile full up --build
   ```

3. Abre http://127.0.0.1:8000/docs.

### Ejemplo: registrar una venta

En Swagger, usa **Try it out** en cada ruta:

1. `POST /api/v1/products` crea un producto. Empieza con `stock: 0`.

   ```json
   { "sku": "CREMA-236", "name": "Crema hidratante 236 ml", "price": 12990 }
   ```

2. `POST /api/v1/stock-movements/restock` le agrega unidades.

   ```json
   { "product_id": 1, "quantity": 10 }
   ```

3. `POST /api/v1/sales` registra la venta. Devuelve los ítems, el precio de cada uno y el total; el stock baja a 8.

   ```json
   { "items": [{ "product_id": 1, "quantity": 2 }] }
   ```

![Respuesta 201 de POST /api/v1/sales con dos ítems, sus precios históricos y el total](docs/img/swagger-sale.png)

Para ver los errores: repite el SKU (409), usa `price: -5` (422) o pide más unidades de las que hay (409).

### Desarrollo local y pruebas

Con Python 3.12 y solo la base en Docker:

```
python -m venv .venv
.venv\Scripts\activate          # en macOS o Linux: source .venv/bin/activate
pip install -e ".[dev]"
docker compose up -d db
alembic upgrade head
uvicorn app.main:app --reload
```

```
pytest -q        # pruebas (las de integración necesitan PostgreSQL)
ruff check .     # lint
```

## Rutas de la API

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/api/v1/health` | Indica si la API está funcionando |
| POST | `/api/v1/products` | Crea un producto |
| GET | `/api/v1/products` | Lista los productos |
| GET | `/api/v1/products/{id}` | Muestra un producto |
| PATCH | `/api/v1/products/{id}` | Cambia el nombre, el precio o si está activo (el SKU y el stock no se editan) |
| POST | `/api/v1/stock-movements/restock` | Agrega stock a un producto y registra el movimiento |
| POST | `/api/v1/sales` | Registra una venta y descuenta el stock |
| GET | `/api/v1/sales/{id}` | Muestra una venta con sus ítems y total |
| GET | `/api/v1/reports/sales-by-day` | Ventas, unidades e ingresos por día (filtros `date_from` y `date_to`) |
| GET | `/api/v1/reports/sales-by-product` | Unidades e ingresos por producto, de mayor a menor ingreso |

## Estructura

```
app/
  main.py          arranca FastAPI y conecta las rutas
  api/routes/      endpoints HTTP
  schemas/         validación de datos de entrada y salida (Pydantic)
  services/        lógica de negocio: ventas, stock y productos
  models/          tablas de la base (SQLAlchemy)
  db/              conexión y sesiones
  core/config.py   variables de entorno
migrations/        versiones del esquema (Alembic)
tests/             pruebas unitarias, de integración y de concurrencia
docs/              arquitectura y decisiones de diseño
```

El recorrido de una petición, el modelo de datos y el porqué de cada decisión están en [`docs/arquitectura.md`](docs/arquitectura.md).

## Próximos pasos

Es la versión 0.1.0. Todavía no tiene autenticación, así que no está pensada para exponerse en internet. Lo pendiente para producción (autenticación, devoluciones, idempotencia de ventas, monitoreo) está detallado en [`docs/arquitectura.md`](docs/arquitectura.md).

## Autor

Nicolás Haly Arroyo
