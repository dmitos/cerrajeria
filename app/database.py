# app/database.py
import aiosqlite
import os

DB_PATH = os.getenv("DB_PATH", "data/cerrajero.db")

async def get_db():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        yield db

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS clientes (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre    TEXT NOT NULL,
                telefono  TEXT,
                direccion TEXT,
                notas     TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS stock (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo           TEXT NOT NULL,
                cantidad       INTEGER NOT NULL DEFAULT 0,
                umbral_alerta  INTEGER NOT NULL DEFAULT 5,
                notas          TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS trabajos (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id     INTEGER REFERENCES clientes(id) ON DELETE SET NULL,
                fecha          TEXT NOT NULL,
                descripcion    TEXT,
                monto_cobrado  REAL NOT NULL DEFAULT 0,
                notas          TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS items_trabajo (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                trabajo_id       INTEGER NOT NULL REFERENCES trabajos(id) ON DELETE CASCADE,
                stock_id         INTEGER REFERENCES stock(id) ON DELETE SET NULL,
                descripcion      TEXT,
                cantidad         INTEGER NOT NULL DEFAULT 1,
                precio_unitario  REAL NOT NULL DEFAULT 0
            )
        """)
        await db.commit()
