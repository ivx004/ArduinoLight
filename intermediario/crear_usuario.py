"""Crea un usuario para la app: imprime la línea que va en USUARIOS dentro de config.py.

Uso:  python crear_usuario.py
"""
from getpass import getpass

from claves import crear_hash

usuario = input("Usuario (sin espacios): ").strip().lower()
if not usuario or " " in usuario or len(usuario) > 32:
    raise SystemExit("Usuario no válido: sin espacios y de 32 caracteres como máximo.")
clave = getpass("Clave (no se muestra mientras escribes): ")
if len(clave) < 8:
    raise SystemExit("Usa una clave de al menos 8 caracteres.")
if getpass("Repite la clave: ") != clave:
    raise SystemExit("Las claves no coinciden.")

print("\nAgrega esta línea dentro de USUARIOS en config.py:\n")
print(f'    "{usuario}": "{crear_hash(clave)}",')
