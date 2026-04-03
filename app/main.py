# app/main.py
from fastapi import FastAPI, Request, Form, Depends
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.database import init_db
from app.auth import crear_sesion, cerrar_sesion, verificar_sesion, login_valido
from app.routers import clientes, trabajos, stock, invoices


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


@app.get("/")
async def root():
    return RedirectResponse(url="/dashboard")


@app.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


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
):
    return templates.TemplateResponse("dashboard.html", {"request": request})
