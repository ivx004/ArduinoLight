"""Tarjeta simulada: responde igual que la UNO R4 WiFi del profesor, pero en tu PC.
Úsala mientras esperas tu turno con la tarjeta real.

Uso:  python tarjeta_simulada.py        (queda escuchando en http://127.0.0.1:8080)
En config.py:  ARDUINO_URL = "http://127.0.0.1:8080"

Igual que la tarjeta real:
  GET /estado          -> {"encendida": false, "grupo": 0}
  GET /luz?estado=1    -> enciende la luz  (estado=0 la apaga)
  Toda petición debe traer el encabezado X-Token con TOKEN_TARJETA de config.py; si no, responde 401.
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())
try:
    import config
    TOKEN = config.TOKEN_TARJETA
except ImportError:
    sys.exit("Falta config.py: copia config_ejemplo.py como config.py.")

luz = {"encendida": False, "grupo": 0}


class Tarjeta(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("X-Token") != TOKEN:
            print("  Rechazada: token incorrecto")
            return self.responder(401, {"error": "no autorizado"})
        if self.path == "/estado":
            return self.responder(200, luz)
        if self.path in ("/luz?estado=0", "/luz?estado=1"):
            luz["encendida"] = self.path.endswith("1")
            print("  [ LUZ ENCENDIDA ]" if luz["encendida"] else "  [ luz apagada ]")
            return self.responder(200, luz)
        return self.responder(404, {"error": "ruta no existe"})

    def do_POST(self):
        self.responder(405, {"error": "metodo no permitido"})

    def responder(self, codigo, datos):
        cuerpo = json.dumps(datos).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *args):
        pass   # sin ruido en la terminal: solo mostramos la luz


print("Tarjeta simulada en http://127.0.0.1:8080  (Ctrl+C para detener)")
print("  [ luz apagada ]")
HTTPServer(("127.0.0.1", 8080), Tarjeta).serve_forever()
