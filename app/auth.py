# app/auth.py
import os
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from fastapi import Request, HTTPException
from fastapi.responses import RedirectResponse

SECRET_KEY = os.getenv("SECRET_KEY", "cambia-esto-en-produccion")
USUARIO = os.getenv("APP_USUARIO", "cerrajero")
PASSWORD = os.getenv("APP_PASSWORD", "1234")

serializer = URLSafeTimedSerializer(SECRET_KEY)

def crear_sesion(response: RedirectResponse) -> RedirectResponse:
    token = serializer.dumps(USUARIO)
    response.set_cookie(
        key="sesion",
        value=token,
        httponly=True,
        max_age=60 * 60 * 24 * 30,
    )
    return response

def cerrar_sesion(response: RedirectResponse) -> RedirectResponse:
    response.delete_cookie("sesion")
    return response

def verificar_sesion(request: Request):
    token = request.cookies.get("sesion")
    if not token:
        raise HTTPException(
            status_code=307,
            headers={"Location": "/login"},
            detail="No autenticado"
        )
    try:
        usuario = serializer.loads(token, max_age=60 * 60 * 24 * 30)
        return usuario
    except (BadSignature, SignatureExpired):
        raise HTTPException(
            status_code=307,
            headers={"Location": "/login"},
            detail="Sesión inválida o expirada"
        )

def login_valido(usuario: str, password: str) -> bool:
    return usuario == USUARIO and password == PASSWORD
