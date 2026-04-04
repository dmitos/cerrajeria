# app/routers/invoices.py
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
import io

from app.database import get_db
from app.auth import verificar_sesion

router = APIRouter(prefix="/invoices")
templates = Jinja2Templates(directory="app/templates")


async def _get_datos_invoice(trabajo_id: int, db):
    cursor = await db.execute(
        """
        SELECT t.*, c.nombre as cliente_nombre, c.telefono as cliente_telefono,
               c.direccion as cliente_direccion
        FROM trabajos t
        LEFT JOIN clientes c ON t.cliente_id = c.id
        WHERE t.id = ?
        """,
        (trabajo_id,),
    )
    trabajo = await cursor.fetchone()
    if not trabajo:
        return None, None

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
    return trabajo, items


@router.get("/{trabajo_id}/vista", response_class=HTMLResponse)
async def vista_invoice(
    request: Request,
    trabajo_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    trabajo, items = await _get_datos_invoice(trabajo_id, db)
    if not trabajo:
        return HTMLResponse("Trabajo no encontrado", status_code=404)

    subtotal = sum(i["cantidad"] * i["precio_unitario"] for i in items)

    return templates.TemplateResponse(request, "invoice/invoice.html", {
        "request": request,
        "trabajo": trabajo,
        "items": items,
        "subtotal": subtotal,
        "total": trabajo["monto_cobrado"],
    })


@router.get("/{trabajo_id}/pdf")
async def descargar_pdf(
    trabajo_id: int,
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    from weasyprint import HTML

    trabajo, items = await _get_datos_invoice(trabajo_id, db)
    if not trabajo:
        return HTMLResponse("Trabajo no encontrado", status_code=404)

    subtotal = sum(i["cantidad"] * i["precio_unitario"] for i in items)

    html_content = templates.get_template("invoice/invoice.html").render({
        "request": None,
        "trabajo": trabajo,
        "items": items,
        "subtotal": subtotal,
        "total": trabajo["monto_cobrado"],
        "pdf_mode": True,
    })

    pdf_bytes = HTML(string=html_content).write_pdf()
    nombre_archivo = f"invoice_{trabajo_id:04d}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={nombre_archivo}"},
    )
