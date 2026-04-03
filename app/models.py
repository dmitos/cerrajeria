# app/models.py
from pydantic import BaseModel
from typing import Optional

# --- Clientes ---

class ClienteBase(BaseModel):
    nombre: str
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    notas: Optional[str] = None

class ClienteCreate(ClienteBase):
    pass

class Cliente(ClienteBase):
    id: int

    class Config:
        from_attributes = True


# --- Stock ---

class StockBase(BaseModel):
    tipo: str
    cantidad: int = 0
    umbral_alerta: int = 5
    notas: Optional[str] = None

class StockCreate(StockBase):
    pass

class Stock(StockBase):
    id: int

    class Config:
        from_attributes = True


# --- Items de trabajo ---

class ItemTrabajoBase(BaseModel):
    stock_id: Optional[int] = None
    descripcion: Optional[str] = None
    cantidad: int = 1
    precio_unitario: float = 0

class ItemTrabajoCreate(ItemTrabajoBase):
    pass

class ItemTrabajo(ItemTrabajoBase):
    id: int
    trabajo_id: int

    class Config:
        from_attributes = True


# --- Trabajos ---

class TrabajoBase(BaseModel):
    cliente_id: Optional[int] = None
    fecha: str
    descripcion: Optional[str] = None
    monto_cobrado: float = 0
    notas: Optional[str] = None

class TrabajoCreate(TrabajoBase):
    items: list[ItemTrabajoCreate] = []

class Trabajo(TrabajoBase):
    id: int
    items: list[ItemTrabajo] = []

    class Config:
        from_attributes = True
