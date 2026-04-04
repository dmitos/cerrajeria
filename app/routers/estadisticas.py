# app/routers/estadisticas.py
from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
from datetime import date, timedelta

from app.database import get_db
from app.auth import verificar_sesion

router = APIRouter(prefix="/estadisticas")
templates = Jinja2Templates(directory="app/templates")


def _get_periodo(periodo: str, desde: str, hasta: str):
    hoy = date.today()
    if periodo == "semana":
        fecha_desde = hoy - timedelta(days=hoy.weekday())
        fecha_hasta = hoy
    elif periodo == "mes":
        fecha_desde = hoy.replace(day=1)
        fecha_hasta = hoy
    elif periodo == "personalizado" and desde and hasta:
        try:
            fecha_desde = date.fromisoformat(desde)
            fecha_hasta = date.fromisoformat(hasta)
        except ValueError:
            fecha_desde = hoy
            fecha_hasta = hoy
    else:
        fecha_desde = hoy
        fecha_hasta = hoy

    return fecha_desde.isoformat(), fecha_hasta.isoformat()


@router.get("/")
async def estadisticas(
    request: Request,
    periodo: str = "hoy",
    desde: str = "",
    hasta: str = "",
    db=Depends(get_db),
    usuario: str = Depends(verificar_sesion),
):
    fecha_desde, fecha_hasta = _get_periodo(periodo, desde, hasta)

    # Trabajos del período
    cursor = await db.execute(
        """
        SELECT t.*, c.nombre as cliente_nombre
        FROM trabajos t
        LEFT JOIN clientes c ON t.cliente_id = c.id
        WHERE t.fecha BETWEEN ? AND ?
        ORDER BY t.fecha DESC
        """,
        (fecha_desde, fecha_hasta),
    )
    trabajos = await cursor.fetchall()

    total_trabajos = len(trabajos)
    total_cobrado = sum(t["monto_cobrado"] for t in trabajos)
    promedio = total_cobrado / total_trabajos if total_trabajos > 0 else 0
    sin_cliente = sum(1 for t in trabajos if not t["cliente_nombre"])

    # Subtotal materiales del período
    cursor = await db.execute(
        """
        SELECT COALESCE(SUM(i.cantidad * i.precio_unitario), 0) as subtotal
        FROM items_trabajo i
        JOIN trabajos t ON i.trabajo_id = t.id
        WHERE t.fecha BETWEEN ? AND ?
        """,
        (fecha_desde, fecha_hasta),
    )
    row = await cursor.fetchone()
    total_materiales = row["subtotal"]
    total_mano_obra = total_cobrado - total_materiales

    # Stock más usado en el período
    cursor = await db.execute(
        """
        SELECT
            COALESCE(i.descripcion, s.tipo, 'Sin descripción') as nombre,
            SUM(i.cantidad) as cantidad_total,
            SUM(i.cantidad * i.precio_unitario) as monto_total
        FROM items_trabajo i
        JOIN trabajos t ON i.trabajo_id = t.id
        LEFT JOIN stock s ON i.stock_id = s.id
        WHERE t.fecha BETWEEN ? AND ?
        GROUP BY COALESCE(i.descripcion, s.tipo)
        ORDER BY cantidad_total DESC
        LIMIT 5
        """,
        (fecha_desde, fecha_hasta),
    )
    stock_mas_usado = await cursor.fetchall()

    # Días más activos
    cursor = await db.execute(
        """
        SELECT
            t.fecha,
            COUNT(*) as cantidad,
            SUM(t.monto_cobrado) as total
        FROM trabajos t
        WHERE t.fecha BETWEEN ? AND ?
        GROUP BY t.fecha
        ORDER BY total DESC
        LIMIT 7
        """,
        (fecha_desde, fecha_hasta),
    )
    dias_activos = await cursor.fetchall()

    # Días de la semana más activos (solo para semana/mes/personalizado)
    cursor = await db.execute(
        """
        SELECT
            CASE CAST(strftime('%w', fecha) AS INTEGER)
                WHEN 0 THEN 'Domingo'
                WHEN 1 THEN 'Lunes'
                WHEN 2 THEN 'Martes'
                WHEN 3 THEN 'Miércoles'
                WHEN 4 THEN 'Jueves'
                WHEN 5 THEN 'Viernes'
                WHEN 6 THEN 'Sábado'
            END as dia_semana,
            COUNT(*) as cantidad,
            SUM(monto_cobrado) as total
        FROM trabajos
        WHERE fecha BETWEEN ? AND ?
        GROUP BY strftime('%w', fecha)
        ORDER BY cantidad DESC
        """,
        (fecha_desde, fecha_hasta),
    )
    dias_semana = await cursor.fetchall()

    return templates.TemplateResponse(request, "estadisticas/index.html", {
        "request": request,
        "periodo": periodo,
        "fecha_desde": fecha_desde,
        "fecha_hasta": fecha_hasta,
        "total_trabajos": total_trabajos,
        "total_cobrado": total_cobrado,
        "promedio": promedio,
        "sin_cliente": sin_cliente,
        "total_materiales": total_materiales,
        "total_mano_obra": total_mano_obra,
        "stock_mas_usado": stock_mas_usado,
        "dias_activos": dias_activos,
        "dias_semana": dias_semana,
        "trabajos": trabajos,
    })
