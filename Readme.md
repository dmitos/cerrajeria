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

