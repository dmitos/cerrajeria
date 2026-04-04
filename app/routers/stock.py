# app/routers/stock.py
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.database import get_db
from app.auth import verificar_sesion

router = APIRouter(prefix="/stock")
templates = Jinja2Templates(directory="app/templates")


@router.get("/")
async def listar_stock(
    request: Request,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    cursor = await db.execute("SELECT * FROM stock ORDER BY tipo")
    items = await cursor.fetchall()

    alertas = [i for i in items if i["cantidad"] <= i["umbral_alerta"]]

    return templates.TemplateResponse(request, "stock/lista.html", {
        "request": request,
        "items": items,
        "alertas": alertas,
    })


@router.get("/nuevo")
async def nuevo_item_page(
    request: Request,
    usuario: str = Depends(verificar_sesion),
):
    return templates.TemplateResponse(request, "stock/form.html", {
        "request": request,
        "item": None,
    })


@router.post("/nuevo")
async def crear_item(
    tipo: str = Form(...),
    cantidad: int = Form(...),
    umbral_alerta: int = Form(5),
    notas: str = Form(""),
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    await db.execute(
        "INSERT INTO stock (tipo, cantidad, umbral_alerta, notas) VALUES (?, ?, ?, ?)",
        (tipo, cantidad, umbral_alerta, notas or None),
    )
    await db.commit()
    return RedirectResponse(url="/stock", status_code=303)


@router.get("/{item_id}/editar")
async def editar_item_page(
    request: Request,
    item_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    cursor = await db.execute("SELECT * FROM stock WHERE id = ?", (item_id,))
    item = await cursor.fetchone()
    if not item:
        return RedirectResponse(url="/stock", status_code=303)
    return templates.TemplateResponse(request, "stock/form.html", {
        "request": request,
        "item": item,
    })


@router.post("/{item_id}/editar")
async def actualizar_item(
    item_id: int,
    tipo: str = Form(...),
    cantidad: int = Form(...),
    umbral_alerta: int = Form(5),
    notas: str = Form(""),
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    await db.execute(
        "UPDATE stock SET tipo=?, cantidad=?, umbral_alerta=?, notas=? WHERE id=?",
        (tipo, cantidad, umbral_alerta, notas or None, item_id),
    )
    await db.commit()
    return RedirectResponse(url="/stock", status_code=303)


@router.post("/{item_id}/ajustar")
async def ajustar_cantidad(
    item_id: int,
    ajuste: int = Form(...),
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    await db.execute(
        "UPDATE stock SET cantidad = MAX(0, cantidad + ?) WHERE id = ?",
        (ajuste, item_id),
    )
    await db.commit()
    return RedirectResponse(url="/stock", status_code=303)


@router.post("/{item_id}/eliminar")
async def eliminar_item(
    item_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    await db.execute("DELETE FROM stock WHERE id = ?", (item_id,))
    await db.commit()
    return RedirectResponse(url="/stock", status_code=303)
