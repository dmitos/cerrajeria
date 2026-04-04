# app/routers/trabajos.py
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from typing import Optional

from app.database import get_db
from app.auth import verificar_sesion

router = APIRouter(prefix="/trabajos")
templates = Jinja2Templates(directory="app/templates")


@router.get("/")
async def listar_trabajos(
    request: Request,
    buscar: Optional[str] = None,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    if buscar:
        cursor = await db.execute(
            """
            SELECT t.*, c.nombre as cliente_nombre
            FROM trabajos t
            LEFT JOIN clientes c ON t.cliente_id = c.id
            WHERE c.nombre LIKE ? OR c.telefono LIKE ? OR t.descripcion LIKE ?
            ORDER BY t.fecha DESC
            """,
            (f"%{buscar}%", f"%{buscar}%", f"%{buscar}%"),
        )
    else:
        cursor = await db.execute(
            """
            SELECT t.*, c.nombre as cliente_nombre
            FROM trabajos t
            LEFT JOIN clientes c ON t.cliente_id = c.id
            ORDER BY t.fecha DESC
            """
        )
    trabajos = await cursor.fetchall()
    return templates.TemplateResponse(request, "trabajos/lista.html", {
        "request": request,
        "trabajos": trabajos,
        "buscar": buscar or "",
    })


@router.get("/nuevo")
async def nuevo_trabajo_page(
    request: Request,
    cliente_id: Optional[int] = None,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    cursor = await db.execute("SELECT * FROM clientes ORDER BY nombre")
    clientes = await cursor.fetchall()
    cursor = await db.execute("SELECT * FROM stock ORDER BY tipo")
    stock = await cursor.fetchall()
    return templates.TemplateResponse(request, "trabajos/form.html", {
        "request": request,
        "trabajo": None,
        "items": [],
        "clientes": clientes,
        "stock": stock,
        "cliente_id_preseleccionado": cliente_id,
    })


@router.post("/nuevo")
async def crear_trabajo(
    request: Request,
    cliente_id: Optional[int] = Form(None),
    fecha: str = Form(...),
    descripcion: str = Form(""),
    monto_cobrado: float = Form(...),
    notas: str = Form(""),
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    cursor = await db.execute(
        "INSERT INTO trabajos (cliente_id, fecha, descripcion, monto_cobrado, notas) VALUES (?, ?, ?, ?, ?)",
        (cliente_id or None, fecha, descripcion or None, monto_cobrado, notas or None),
    )
    trabajo_id = cursor.lastrowid

    form = await request.form()
    await _procesar_items(form, trabajo_id, db)

    await db.commit()
    return RedirectResponse(url=f"/trabajos/{trabajo_id}", status_code=303)


@router.get("/{trabajo_id}")
async def ver_trabajo(
    request: Request,
    trabajo_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    cursor = await db.execute(
        """
        SELECT t.*, c.nombre as cliente_nombre
        FROM trabajos t
        LEFT JOIN clientes c ON t.cliente_id = c.id
        WHERE t.id = ?
        """,
        (trabajo_id,),
    )
    trabajo = await cursor.fetchone()
    if not trabajo:
        return RedirectResponse(url="/trabajos", status_code=303)

    cursor = await db.execute(
        """
        SELECT i.*, s.tipo as stock_tipo
        FROM items_trabajo i
        LEFT JOIN stock s ON i.stock_id = s.id
        WHERE i.trabajo_id = ?
        """,
        (trabajo_id,),
    )
    items = await cursor.fetchall()
    return templates.TemplateResponse(request, "trabajos/detalle.html", {
        "request": request,
        "trabajo": trabajo,
        "items": items,
    })


@router.get("/{trabajo_id}/editar")
async def editar_trabajo_page(
    request: Request,
    trabajo_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    cursor = await db.execute("SELECT * FROM trabajos WHERE id = ?", (trabajo_id,))
    trabajo = await cursor.fetchone()
    if not trabajo:
        return RedirectResponse(url="/trabajos", status_code=303)

    cursor = await db.execute(
        "SELECT * FROM items_trabajo WHERE trabajo_id = ?", (trabajo_id,)
    )
    items = await cursor.fetchall()
    cursor = await db.execute("SELECT * FROM clientes ORDER BY nombre")
    clientes = await cursor.fetchall()
    cursor = await db.execute("SELECT * FROM stock ORDER BY tipo")
    stock = await cursor.fetchall()
    return templates.TemplateResponse(request, "trabajos/form.html", {
        "request": request,
        "trabajo": trabajo,
        "items": items,
        "clientes": clientes,
        "stock": stock,
        "cliente_id_preseleccionado": None,
    })


@router.post("/{trabajo_id}/editar")
async def actualizar_trabajo(
    request: Request,
    trabajo_id: int,
    cliente_id: Optional[int] = Form(None),
    fecha: str = Form(...),
    descripcion: str = Form(""),
    monto_cobrado: float = Form(...),
    notas: str = Form(""),
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    await db.execute(
        "UPDATE trabajos SET cliente_id=?, fecha=?, descripcion=?, monto_cobrado=?, notas=? WHERE id=?",
        (cliente_id or None, fecha, descripcion or None, monto_cobrado, notas or None, trabajo_id),
    )

    # Devolver stock de los items anteriores antes de reemplazarlos
    cursor = await db.execute(
        "SELECT stock_id, cantidad FROM items_trabajo WHERE trabajo_id = ?", (trabajo_id,)
    )
    items_anteriores = await cursor.fetchall()
    for item in items_anteriores:
        if item["stock_id"]:
            await db.execute(
                "UPDATE stock SET cantidad = cantidad + ? WHERE id = ?",
                (item["cantidad"], item["stock_id"]),
            )

    await db.execute("DELETE FROM items_trabajo WHERE trabajo_id = ?", (trabajo_id,))

    form = await request.form()
    await _procesar_items(form, trabajo_id, db)

    await db.commit()
    return RedirectResponse(url=f"/trabajos/{trabajo_id}", status_code=303)


@router.post("/{trabajo_id}/eliminar")
async def eliminar_trabajo(
    trabajo_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    # Devolver stock antes de eliminar
    cursor = await db.execute(
        "SELECT stock_id, cantidad FROM items_trabajo WHERE trabajo_id = ?", (trabajo_id,)
    )
    items = await cursor.fetchall()
    for item in items:
        if item["stock_id"]:
            await db.execute(
                "UPDATE stock SET cantidad = cantidad + ? WHERE id = ?",
                (item["cantidad"], item["stock_id"]),
            )

    await db.execute("DELETE FROM trabajos WHERE id = ?", (trabajo_id,))
    await db.commit()
    return RedirectResponse(url="/trabajos", status_code=303)


async def _procesar_items(form, trabajo_id: int, db):
    """
    Lee los items del form y los inserta en items_trabajo.
    El form envía listas: stock_id[], descripcion[], cantidad[], precio_unitario[]
    Descuenta stock por cada item que tenga stock_id.
    """
    stock_ids = form.getlist("stock_id[]")
    descripciones = form.getlist("descripcion[]")
    cantidades = form.getlist("cantidad[]")
    precios = form.getlist("precio_unitario[]")

    for i in range(len(cantidades)):
        cantidad = int(cantidades[i]) if cantidades[i] else 0
        if cantidad <= 0:
            continue

        stock_id = int(stock_ids[i]) if stock_ids[i] else None
        descripcion = descripciones[i] if i < len(descripciones) else None
        precio = float(precios[i]) if precios[i] else 0

        await db.execute(
            """
            INSERT INTO items_trabajo (trabajo_id, stock_id, descripcion, cantidad, precio_unitario)
            VALUES (?, ?, ?, ?, ?)
            """,
            (trabajo_id, stock_id, descripcion or None, cantidad, precio),
        )

        if stock_id:
            await db.execute(
                "UPDATE stock SET cantidad = cantidad - ? WHERE id = ?",
                (cantidad, stock_id),
            )
