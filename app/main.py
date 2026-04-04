# app/main.py
from fastapi import FastAPI, Request, Form, Depends
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.database import init_db, get_db
from app.auth import crear_sesion, cerrar_sesion, verificar_sesion, login_valido
from app.routers import clientes, trabajos, stock, invoices, estadisticas


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

app.include_router(clientes.router)
app.include_router(trabajos.router)
app.include_router(stock.router)
app.include_router(invoices.router)
app.include_router(estadisticas.router)


@app.get("/")
async def root():
    return RedirectResponse(url="/dashboard")


@app.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {"request": request})


@app.post("/login")
async def login(
    usuario: str = Form(...),
    password: str = Form(...),
):
    if not login_valido(usuario, password):
        return RedirectResponse(url="/login?error=1", status_code=303)
    response = RedirectResponse(url="/dashboard", status_code=303)
    return crear_sesion(response)


@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/login", status_code=303)
    return cerrar_sesion(response)


@app.get("/dashboard")
async def dashboard(
    request: Request,
    usuario: str = Depends(verificar_sesion),
    db=Depends(get_db),
):
    cursor = await db.execute("SELECT COUNT(*) as total FROM clientes")
    row = await cursor.fetchone()
    total_clientes = row["total"]

    cursor = await db.execute("SELECT COUNT(*) as total FROM trabajos")
    row = await cursor.fetchone()
    total_trabajos = row["total"]

    cursor = await db.execute("SELECT COUNT(*) as total FROM stock")
    row = await cursor.fetchone()
    total_stock = row["total"]

    cursor = await db.execute(
        "SELECT * FROM stock WHERE cantidad <= umbral_alerta ORDER BY tipo"
    )
    alertas_stock = await cursor.fetchall()

    cursor = await db.execute(
        """
        SELECT t.*, c.nombre as cliente_nombre
        FROM trabajos t
        LEFT JOIN clientes c ON t.cliente_id = c.id
        ORDER BY t.fecha DESC
        LIMIT 5
        """
    )
    trabajos_recientes = await cursor.fetchall()

    return templates.TemplateResponse(request, "dashboard.html", {
        "request": request,
        "total_clientes": total_clientes,
        "total_trabajos": total_trabajos,
        "total_stock": total_stock,
        "alertas_stock": alertas_stock,
        "trabajos_recientes": trabajos_recientes,
    })
