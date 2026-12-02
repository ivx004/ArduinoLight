"""Inicia el intermediario con HTTPS.

Uso:  python iniciar.py

Antes de arrancar revisa que estén config.py, cert.pem y key.pem, y que el
certificado tenga la IP actual de este PC. Luego muestra qué IP escribir en la app.
Para detenerlo: Ctrl+C
"""
import ipaddress
import os
import socket
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())


def ip_de_este_pc() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))   # no envía nada: solo elige la interfaz de red
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


faltan = [nombre for nombre in ("config.py", "cert.pem", "key.pem") if not os.path.exists(nombre)]
if "config.py" in faltan:
    sys.exit("Falta config.py: copia config_ejemplo.py como config.py y complétalo.")
if faltan:
    sys.exit("Falta el certificado: ejecuta primero  python crear_certificado.py")

import config  # noqa: E402  (se importa después de revisar que existe)
import uvicorn  # noqa: E402
from cryptography import x509  # noqa: E402

ip = ip_de_este_pc()
with open("cert.pem", "rb") as archivo:
    certificado = x509.load_pem_x509_certificate(archivo.read())
san = certificado.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
ips_del_certificado = [str(x) for x in san.get_values_for_type(x509.IPAddress)]

print("\n  Intermediario Luz Segura (HTTPS)")
print(f"  IP de este PC:        {ip}")
print(f"  En la app escribe:    {ip}   (puerto {config.PUERTO})")
print(f"  Probar en este PC:    https://127.0.0.1:{config.PUERTO}/docs")
print(f"  Tarjeta configurada:  {config.ARDUINO_URL}")
if ip not in ips_del_certificado:
    print("\n  ATENCIÓN: el certificado es para", ", ".join(ips_del_certificado))
    print(f"  pero este PC hoy tiene la IP {ip}. La app va a rechazar la conexión.")
    print("  Solución: python crear_certificado.py  y vuelve a copiar cert.pem a la app.")
print("  Para detener: Ctrl+C\n")

uvicorn.run("main:app", host="0.0.0.0", port=config.PUERTO,
            ssl_certfile="cert.pem", ssl_keyfile="key.pem")
