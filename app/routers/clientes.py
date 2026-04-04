# app/routers/clientes.py
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from typing import Optional

from app.database import get_db
from app.auth import verificar_sesion

router = APIRouter(prefix="/clientes")
templates = Jinja2Templates(directory="app/templates")


@router.get("/")
async def listar_clientes(
    request: Request,
    buscar: Optional[str] = None,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    if buscar:
        cursor = await db.execute(
            "SELECT * FROM clientes WHERE nombre LIKE ? OR telefono LIKE ? ORDER BY nombre",
            (f"%{buscar}%", f"%{buscar}%"),
        )
    else:
        cursor = await db.execute("SELECT * FROM clientes ORDER BY nombre")
    clientes = await cursor.fetchall()
    return templates.TemplateResponse(request, "clientes/lista.html", {
        "request": request,
        "clientes": clientes,
        "buscar": buscar or "",
    })


@router.get("/nuevo")
async def nuevo_cliente_page(
    request: Request,
    usuario: str = Depends(verificar_sesion),
):
    return templates.TemplateResponse(request, "clientes/form.html", {
        "request": request,
        "cliente": None,
    })


@router.post("/nuevo")
async def crear_cliente(
    nombre: str = Form(...),
    telefono: str = Form(""),
    direccion: str = Form(""),
    notas: str = Form(""),
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    await db.execute(
        "INSERT INTO clientes (nombre, telefono, direccion, notas) VALUES (?, ?, ?, ?)",
        (nombre, telefono or None, direccion or None, notas or None),
    )
    await db.commit()
    return RedirectResponse(url="/clientes", status_code=303)


@router.get("/{cliente_id}")
async def ver_cliente(
    request: Request,
    cliente_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    cursor = await db.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,))
    cliente = await cursor.fetchone()
    if not cliente:
        return RedirectResponse(url="/clientes", status_code=303)

    cursor = await db.execute(
        "SELECT * FROM trabajos WHERE cliente_id = ? ORDER BY fecha DESC",
        (cliente_id,),
    )
    trabajos = await cursor.fetchall()
    return templates.TemplateResponse(request, "clientes/detalle.html", {
        "request": request,
        "cliente": cliente,
        "trabajos": trabajos,
    })


@router.get("/{cliente_id}/editar")
async def editar_cliente_page(
    request: Request,
    cliente_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    cursor = await db.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,))
    cliente = await cursor.fetchone()
    if not cliente:
        return RedirectResponse(url="/clientes", status_code=303)
    return templates.TemplateResponse(request, "clientes/form.html", {
        "request": request,
        "cliente": cliente,
    })


@router.post("/{cliente_id}/editar")
async def actualizar_cliente(
    cliente_id: int,
    nombre: str = Form(...),
    telefono: str = Form(""),
    direccion: str = Form(""),
    notas: str = Form(""),
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    await db.execute(
        "UPDATE clientes SET nombre=?, telefono=?, direccion=?, notas=? WHERE id=?",
        (nombre, telefono or None, direccion or None, notas or None, cliente_id),
    )
    await db.commit()
    return RedirectResponse(url=f"/clientes/{cliente_id}", status_code=303)


@router.post("/{cliente_id}/eliminar")
async def eliminar_cliente(
    cliente_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    await db.execute("DELETE FROM clientes WHERE id = ?", (cliente_id,))
    await db.commit()
    return RedirectResponse(url="/clientes", status_code=303)
