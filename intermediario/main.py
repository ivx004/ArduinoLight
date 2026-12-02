"""
Intermediario Luz Segura (FastAPI)
Aplicaciones Móviles para IoT (TI3V42) - INACAP Coyhaique

La app Android habla SOLO con este programa, y siempre por HTTPS.
Por cada orden, el intermediario:
  1. revisa quién eres: login con usuario y clave, que entrega un token de sesión;
  2. valida la orden: solo acepta {"encender": true} o {"encender": false};
  3. reenvía la orden a la tarjeta con el token de tu grupo (encabezado X-Token);
  4. anota quién hizo qué en registro.log.

Endpoints:
  GET  /        comprobar que el intermediario responde
  POST /login   {"usuario": "...", "clave": "..."}   -> {"token", "usuario", "vence_en_segundos"}
  GET  /luz     Authorization: Bearer <token>         -> {"encendida": true | false}
  POST /luz     Authorization: Bearer <token>
                {"encender": true | false}           -> {"encendida": true | false}
  POST /logout  Authorization: Bearer <token>
  /docs         página para probar todo desde el navegador

Se inicia con:  python iniciar.py   (HTTPS con cert.pem y key.pem)
"""
import json
import logging
import secrets
import time
import urllib.error
import urllib.request
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, StrictBool

import config
from claves import verificar_clave

app = FastAPI(
    title="Intermediario Luz Segura",
    description="La app inicia sesión aquí y el intermediario le pasa las órdenes a la tarjeta.",
    version="1.0",
)

# ---------- registro: quién hizo qué, en registro.log y en la terminal ----------
registro = logging.getLogger("luz")
registro.setLevel(logging.INFO)
registro.propagate = False
_formato = logging.Formatter("%(asctime)s  %(message)s", "%H:%M:%S")
for _destino in (logging.FileHandler("registro.log", encoding="utf-8"), logging.StreamHandler()):
    _destino.setFormatter(_formato)
    registro.addHandler(_destino)

# ---------- sesiones: token -> usuario y hora en que vence (solo en memoria) ----------
SESIONES = {}

# Las llamadas a la tarjeta van directo por la red local, nunca por un proxy
_conexion_directa = urllib.request.build_opener(urllib.request.ProxyHandler({}))


# ---------- modelos: la forma exacta de lo que entra y lo que sale ----------
class Credenciales(BaseModel):
    usuario: str = Field(min_length=1, max_length=32)
    clave: str = Field(min_length=1, max_length=64)


class Sesion(BaseModel):
    token: str
    usuario: str
    vence_en_segundos: int


class OrdenLuz(BaseModel):
    model_config = {"extra": "forbid"}   # un campo de más: dato inválido
    encender: StrictBool                 # solo true o false: ni "1", ni 1, ni "sí"


class EstadoLuz(BaseModel):
    encendida: bool


# ---------- utilidades ----------
def ip_de(request: Request) -> str:
    return request.client.host if request.client else "?"


def pedir_a_tarjeta(ruta: str) -> dict:
    """Llama a la tarjeta por HTTP con el token del grupo y devuelve su respuesta JSON."""
    orden = urllib.request.Request(config.ARDUINO_URL + ruta, headers={"X-Token": config.TOKEN_TARJETA})
    try:
        with _conexion_directa.open(orden, timeout=5) as respuesta:
            return json.loads(respuesta.read())
    except urllib.error.HTTPError as error:
        registro.warning("La tarjeta rechazó la orden: HTTP %s", error.code)
        raise HTTPException(status_code=502,
                            detail=f"La tarjeta rechazó la orden (HTTP {error.code}): revisa TOKEN_TARJETA")
    except (urllib.error.URLError, OSError, ValueError) as error:
        registro.warning("La tarjeta no responde en %s: %s", config.ARDUINO_URL, error)
        raise HTTPException(status_code=504,
                            detail="La tarjeta no responde: revisa ARDUINO_URL y que esté en tu red")


# ---------- autenticación: cada endpoint protegido exige un token válido ----------
bearer = HTTPBearer(auto_error=False)


def usuario_actual(credenciales: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> str:
    if credenciales is None:
        raise HTTPException(status_code=401, detail="Falta el token: inicia sesión",
                            headers={"WWW-Authenticate": "Bearer"})
    sesion = SESIONES.get(credenciales.credentials)
    if sesion is None or sesion["vence"] < time.time():
        SESIONES.pop(credenciales.credentials, None)
        raise HTTPException(status_code=401, detail="Sesión inválida o vencida: inicia sesión de nuevo",
                            headers={"WWW-Authenticate": "Bearer"})
    return sesion["usuario"]


# ---------- endpoints ----------
@app.get("/")
def inicio():
    return {"servicio": "Intermediario Luz Segura", "estado": "funcionando", "documentacion": "/docs"}


@app.post("/login", response_model=Sesion)
def login(datos: Credenciales, request: Request):
    usuario = datos.usuario.strip().lower()
    guardada = config.USUARIOS.get(usuario)
    if guardada is None or not verificar_clave(datos.clave, guardada):
        registro.info("%s  LOGIN FALLIDO  usuario=%r", ip_de(request), usuario)
        # mismo mensaje si falla el usuario o la clave: no revela qué usuarios existen
        raise HTTPException(status_code=401, detail="Usuario o clave incorrectos")
    token = secrets.token_urlsafe(32)
    SESIONES[token] = {"usuario": usuario, "vence": time.time() + config.SESION_MINUTOS * 60}
    registro.info("%s  LOGIN  %s", ip_de(request), usuario)
    return Sesion(token=token, usuario=usuario, vence_en_segundos=int(config.SESION_MINUTOS * 60))


@app.get("/luz", response_model=EstadoLuz)
def ver_luz(usuario: str = Depends(usuario_actual)):
    datos = pedir_a_tarjeta("/estado")
    return EstadoLuz(encendida=bool(datos.get("encendida")))


@app.post("/luz", response_model=EstadoLuz)
def cambiar_luz(orden: OrdenLuz, request: Request, usuario: str = Depends(usuario_actual)):
    datos = pedir_a_tarjeta("/luz?estado=1" if orden.encender else "/luz?estado=0")
    registro.info("%s  %s  LUZ %s", ip_de(request), usuario, "ENCENDIDA" if orden.encender else "apagada")
    return EstadoLuz(encendida=bool(datos.get("encendida")))


@app.post("/logout")
def logout(credenciales: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
           usuario: str = Depends(usuario_actual)):
    SESIONES.pop(credenciales.credentials, None)
    registro.info("LOGOUT  %s", usuario)
    return {"ok": True}
