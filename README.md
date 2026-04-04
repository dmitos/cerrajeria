# Cerrajero App

Aplicación web self-hosted para gestión de trabajos, clientes, stock e invoices de un cerrajero independiente.

## Stack

- **Backend:** FastAPI + Jinja2 (server-side rendering)
- **Base de datos:** SQLite (archivo único, sin servidor)
- **PDF:** WeasyPrint (genera invoices desde templates HTML)
- **Package manager:** uv
- **Deploy:** Docker Compose + Tailscale Funnel
- **Servidor:** Fujitsu (self-hosted)

## Acceso

Login simple con usuario y contraseña vía `.env`. Un solo usuario. La app es accesible desde el celular del cerrajero a través de Tailscale Funnel, sin instalar nada en el teléfono.

## Modelo de datos

### Tablas

**clientes**
- id, nombre, teléfono, dirección

**trabajos**
- id, cliente_id, fecha, descripcion, monto_cobrado, notas

**items_trabajo** *(opcional por trabajo)*
- id, trabajo_id, stock_id, cantidad, precio_unitario
- Solo existe si el trabajo consumió materiales del stock
- Un mismo trabajo puede tener cero, uno o varios items

**stock**
- id, tipo, cantidad, umbral_alerta

### Lógica clave

Un trabajo puede ser:
- Solo mano de obra (apertura de emergencia) → sin items_trabajo, no toca el stock
- Solo materiales (copia de llave) → con items_trabajo, descuenta stock
- Mixto (apertura + cambio de cerradura) → con items_trabajo para los materiales usados

El invoice se genera siempre desde `trabajos` + sus `items_trabajo` asociados.

El stock se descuenta automáticamente al guardar los items_trabajo.

Las alertas de stock se evalúan en tiempo real en el dashboard cuando la cantidad baja del umbral configurado.

## Estructura del proyecto
```
cerrajero/
├── README.md
├── docker-compose.yml
├── Dockerfile
├── .env
├── pyproject.toml
├── uv.lock
├── .venv/              # en .gitignore
├── app/
│   ├── main.py           # App FastAPI, rutas principales
│   ├── auth.py           # Login, sesión
│   ├── database.py       # Conexión SQLite, creación de tablas
│   ├── models.py         # Schemas Pydantic
│   ├── routers/
│   │   ├── clientes.py
│   │   ├── trabajos.py
│   │   ├── stock.py
│   │   └── invoices.py   # Genera PDF con WeasyPrint
│   ├── templates/        # Jinja2, mobile-first
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── dashboard.html
│   │   ├── clientes/
│   │   ├── trabajos/
│   │   ├── stock/
│   │   └── invoice/
│   └── static/
│       └── style.css     # Bootstrap 5 CDN + ajustes
└── data/
	└── cerrajero.db      # Volumen Docker, persiste entre reinicios
```

## Setup inicial
```bash
# Crear estructura de carpetas y archivos
mkdir -p cerrajero/app/routers \
          cerrajero/app/templates/{clientes,trabajos,stock,invoice} \
          cerrajero/app/static \
          cerrajero/data

touch cerrajero/docker-compose.yml \
      cerrajero/Dockerfile \
      cerrajero/.env \
      cerrajero/app/main.py \
      cerrajero/app/auth.py \
      cerrajero/app/database.py \
      cerrajero/app/models.py \
      cerrajero/app/routers/clientes.py \
      cerrajero/app/routers/trabajos.py \
      cerrajero/app/routers/stock.py \
      cerrajero/app/routers/invoices.py \
      cerrajero/app/templates/base.html \
      cerrajero/app/templates/login.html \
      cerrajero/app/templates/dashboard.html \
      cerrajero/app/static/style.css

# Inicializar proyecto con uv
cd cerrajero
uv init
uv add fastapi uvicorn jinja2 python-multipart itsdangerous weasyprint aiosqlite

# Generar SECRET_KEY
python -c "import secrets; print(secrets.token_hex(32))"

# Inicializar git
git init
echo ".venv/" >> .gitignore
echo "data/" >> .gitignore
echo ".env" >> .gitignore
```

## Variables de entorno
```bash
# .env
SECRET_KEY=tu-clave-generada
APP_USUARIO=cerrajero
APP_PASSWORD=tu-password-seguro
DB_PATH=data/cerrajero.db
```

## Dependencias

Gestionadas con `uv`. Definidas en `pyproject.toml`, reproducibles via `uv.lock`.
fastapi
uvicorn
jinja2
python-multipart
itsdangerous
weasyprint
aiosqlite

## Docker
```bash
# Levantar
docker compose up -d

# Ver logs
docker compose logs -f

# Detener
docker compose down
```

Puerto externo: `8100` → puerto interno del contenedor: `8000`.

El archivo `data/cerrajero.db` se monta como volumen para que la base de datos persista entre reinicios del contenedor.

- Documentar comando para borrar archivo de BD
```rm data/cerrajero.db```
- Explicar que al reiniciar se crea BD vacía automáticamente

## Commits

- [x] `init: estructura base del proyecto`
- [x] `init: uv, pyproject.toml, .gitignore`
- [x] `chore: agregar .env al .gitignore`
- [x] `feat: database.py — tablas clientes, trabajos, items_trabajo, stock`
- [x] `feat: models.py — schemas Pydantic`
- [x] `feat: auth.py — login y sesión con cookie firmada`
- [x] `feat: main.py — app FastAPI, lifespan, login, dashboard`
- [x] `feat: clientes — listado, búsqueda, CRUD completo`
- [x] `feat: trabajos — CRUD completo, items con descuento y devolución de stock`
- [x] `feat: stock — CRUD, ajuste de cantidad, alertas por umbral`
- [x] `feat: invoices — vista HTML y descarga PDF con WeasyPrint`
- [x] `feat: templates base — layout, login, dashboard y estilos`
- [x] `feat: templates clientes — lista, form y detalle`
- [x] `feat: templates trabajos — lista, form dinámico y detalle`
- [x] `feat: templates stock — lista con ajuste rápido y form`
- [x] `feat: template invoice — vista HTML, PDF y versión imprimible`
- [x] `feat: dashboard — contadores, alertas de stock y últimos trabajos`
- [x] `feat: Dockerfile y docker-compose.yml`
- [x] `chore: cambiar puerto externo a 8100`
- [x] `refac: Agregado botón "Cancelar" en crear/editar trabajo`
- [x] `refac: Botón "Eliminar" movido al formulario de edición (solo visible al editar)`
- [x] `refac: Removido botón eliminar de página de detalle`
- [x] `refac: Mejorada búsqueda: ahora incluye teléfono del cliente`
