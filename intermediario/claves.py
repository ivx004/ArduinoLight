"""Claves guardadas como hash: config.py nunca tiene una clave en texto.

PBKDF2 aplica SHA-256 muchas veces sobre la clave más una "sal" al azar.
Así, aunque alguien lea config.py, no puede saber la clave, y dos usuarios
con la misma clave tienen hashes distintos.
"""
import hashlib
import hmac
import secrets

ITERACIONES = 200_000


def crear_hash(clave: str) -> str:
    sal = secrets.token_hex(16)
    resumen = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), ITERACIONES).hex()
    return f"pbkdf2_sha256${ITERACIONES}${sal}${resumen}"


def verificar_clave(clave: str, guardada: str) -> bool:
    try:
        _, iteraciones, sal, esperado = guardada.split("$")
        resumen = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), int(iteraciones)).hex()
    except ValueError:
        return False
    return hmac.compare_digest(resumen, esperado)   # compara sin dar pistas por el tiempo
