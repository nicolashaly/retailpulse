# RetailPulse API

API REST de inventario y ventas. Versión 0.1.0, en desarrollo: **no está lista
para producción.**

## Qué incluye hoy

- FastAPI + `/docs` (Swagger/OpenAPI).
- Modelos ORM y migración Alembic para **products**, **sales**, **sale_items**, **stock_movements**.
- PostgreSQL con Docker Compose.
- Endpoints funcionales `GET /api/v1/health`, `POST /api/v1/products`,
  `GET /api/v1/products`, `GET /api/v1/products/{id}`,
  `POST /api/v1/stock-movements/restock`, `POST /api/v1/sales` y
  `GET /api/v1/sales/{id}`.
- Pruebas unitarias y de integración. GitHub Actions corre el lint y todas las
  pruebas contra PostgreSQL.

![Endpoints de RetailPulse en Swagger: health, products, sales y stock_movements](docs/img/swagger-endpoints.png)

## Requisitos

- Windows con PowerShell y **Python 3.12 o superior**.
- **Docker Desktop** encendido (para PostgreSQL). También se puede usar
  PostgreSQL instalado localmente si se ajusta `DATABASE_URL`.
- VS Code con extensiones Python y Pylance.

## Arranque rápido en Windows (PowerShell)

Ejecutar desde la raíz del repositorio:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env

docker compose up -d db
alembic upgrade head
uvicorn app.main:app --reload
```

- Antes de `docker compose up`, cambia `cambia-esta-clave` en `.env` por una
  contraseña propia, la misma en `POSTGRES_PASSWORD` y en `DATABASE_URL`.
  PostgreSQL la fija al crear la base por primera vez.
- Si no tienes Python 3.12 exactamente, usa `py -3 -m venv .venv` con otra
  versión compatible, o `python -m venv .venv`.
- Si PowerShell bloquea `Activate.ps1`, ejecuta en esa terminal:
  `Set-ExecutionPolicy -Scope Process Bypass`, y vuelve a activar el entorno.
- Si Docker indica que `5432` está ocupado, revisa si ya tienes PostgreSQL
  local. No levantes otra base en el mismo puerto sin cambiar la configuración.

Abrir en navegador:

- Documentación y pruebas manuales: http://127.0.0.1:8000/docs
- Salud de la API: http://127.0.0.1:8000/api/v1/health

### Crear tu primer producto

En Swagger, abre `POST /api/v1/products` y presiona **Try it out**:

```json
{
  "sku": "CREMA-236",
  "name": "Crema hidratante 236 ml",
  "price": 12990
}
```

Resultado esperado: HTTP **201** con un ID asignado y `stock: 0`.

Consulta `GET /api/v1/products` para verlo. Repite el SKU para probar HTTP **409**.
Introduce `price: -5` para comprobar HTTP **422**.

### Registrar una venta

El producto empieza sin stock. Primero agrégale unidades con
`POST /api/v1/stock-movements/restock`:

```json
{ "product_id": 1, "quantity": 10 }
```

Después, en `POST /api/v1/sales`:

```json
{ "items": [{ "product_id": 1, "quantity": 2 }] }
```

Resultado esperado: HTTP **201** con los ítems, el precio y el nombre de cada
producto al momento de la venta, y el `total`. El stock baja a 8.

![Respuesta 201 de POST /api/v1/sales con dos ítems, sus precios históricos y el total](docs/img/swagger-sale.png)

Pide más unidades de las que hay para obtener HTTP **409**, o un `product_id`
inexistente para obtener HTTP **404**.

Para consultar la venta después, usa `GET /api/v1/sales/{id}` con el `id` de la
respuesta. Devuelve los mismos datos, aunque el producto haya cambiado de precio
o de nombre. Un `id` inexistente devuelve HTTP **404**.

## Ejecución alternativa: todo en Docker

```powershell
Copy-Item .env.example .env
# No ejecutar uvicorn local simultáneamente en puerto 8000.
docker compose --profile full up --build
```

La API en Docker aplica `alembic upgrade head` antes de arrancar. Este método
es útil para verificar contenedores; para desarrollar y depurar con VS Code es más
cómodo usar **Python local + PostgreSQL en Docker**.

## Pruebas

```powershell
pytest -q
ruff check .
```

Todas las pruebas necesitan `.env` (o `DATABASE_URL` definida), aunque las
unitarias no se conecten a la base. Las pruebas unitarias no necesitan
PostgreSQL. Las de integración
(`pytest -m integration`) usan la base real con la migración aplicada. Casi todas
corren dentro de una transacción que se revierte al final, así que no dejan datos.
Las de concurrencia (`tests/test_concurrency.py`) necesitan dos transacciones
reales que se vean entre sí: confirman sus datos y al terminar borran solo lo que
crearon.

Si PostgreSQL no está disponible en tu equipo, las pruebas de integración se
omiten. En CI no pueden omitirse: GitHub Actions levanta PostgreSQL en un
contenedor y aplica las migraciones antes de correr las pruebas. Si la base no
responde, falla el paso de migraciones y el CI queda en rojo.

## Mapa del proyecto

```text
app/
  main.py                 # Crea FastAPI e incluye routers.
  api/routes/             # Endpoints HTTP.
  schemas/                # Contratos y validación de JSON (Pydantic).
  services/               # Lógica de negocio y consultas.
  models/                 # Estructura relacional (SQLAlchemy ORM).
  db/                     # Base declarativa, Engine, Session.
  core/config.py          # Variables de entorno.
migrations/                # Historial de versiones de tablas (Alembic).
tests/                     # Pruebas automatizadas.
docs/                      # Arquitectura y decisiones de diseño.
compose.yaml               # PostgreSQL en contenedor; API opcional.
```

## Notas técnicas

- Se utilizan precios en **CLP enteros**. No utilizar `FLOAT` para dinero.
- `products.stock` nunca debería modificarse sin registrar un movimiento.
- El reabastecimiento bloquea la fila del producto con `SELECT ... FOR UPDATE` y
  guarda el stock y el movimiento en una sola transacción. Así, dos peticiones
  simultáneas no pierden unidades al actualizar el mismo stock.
- Una venta bloquea todos sus productos con una sola consulta
  `SELECT ... FOR UPDATE` ordenada por `id`. Si todas las ventas bloquean en el
  mismo orden, dos ventas simultáneas no pueden quedar esperándose entre sí
  (deadlock).
- Dos pruebas comprueban el bloqueo de fila con transacciones reales en paralelo:
  mientras una transacción tiene el producto bloqueado, un reabastecimiento no
  pierde unidades y una venta no vende stock que ya no existe. Si se quita el
  `FOR UPDATE` de los servicios, ambas pruebas fallan.
- Una venta es todo o nada: si un producto no existe (404), está inactivo (409) o
  no tiene stock suficiente (409), no se guarda nada.
- `sale_items` guarda `unit_price` y `product_name` tal como estaban al momento de
  la venta. Si el producto cambia después, la venta no cambia.
- Las reglas de base de datos complementan, no sustituyen, la validación de la API.
- La configuración se carga desde variables de entorno o desde `.env` (excluido
  de Git). El código no tiene contraseñas por defecto: si falta `DATABASE_URL`,
  la aplicación no arranca, y si falta `POSTGRES_PASSWORD`, `docker compose` se
  detiene con un mensaje que indica qué definir.
- Esta API todavía **no tiene autenticación**: no exponer públicamente.
- `GET /health` comprueba la aplicación, no garantiza disponibilidad de DB.
