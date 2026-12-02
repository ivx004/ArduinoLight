# Configuración del intermediario.
# 1. Copia este archivo como config.py   (Windows: copy config_ejemplo.py config.py
#                                          Mac:     cp config_ejemplo.py config.py)
# 2. Completa tus datos en config.py.
# config.py NO se sube al repositorio: tiene el token de tu grupo (está en .gitignore).

# Dónde está la tarjeta.
#   Mientras esperas tu turno: la tarjeta simulada en tu PC (python tarjeta_simulada.py)
ARDUINO_URL = "http://127.0.0.1:8080"
#   En tu turno: la IP que muestra la tarjeta en su matriz LED, por ejemplo
# ARDUINO_URL = "http://192.168.43.57"

# Token de tu grupo para la tarjeta. Te lo entrega el profesor, por ejemplo "G3-K7PX4MQ2".
# Con la tarjeta simulada sirve cualquier valor.
TOKEN_TARJETA = "G0-PRUEBA"

# Opcional: carpeta res/raw de tu proyecto Android. Si la completas, crear_certificado.py
# copia ahí el certificado nuevo (como intermediario_cert.pem) cada vez que lo creas.
#   Windows: r"C:\Users\tu-usuario\AndroidStudioProjects\LuzSegura\app\src\main\res\raw"
#   Mac:     "/Users/tu-usuario/AndroidStudioProjects/LuzSegura/app/src/main/res/raw"
RUTA_CERT_APP = ""

# Puerto HTTPS del intermediario y minutos que dura una sesión de la app
PUERTO = 8443
SESION_MINUTOS = 30

# Usuarios de la app. La clave se guarda como hash, nunca en texto.
# Usuario de prueba:  grupo / Luz-Segura-2026
# Crea el tuyo con:   python crear_usuario.py   y borra el de prueba.
USUARIOS = {
    "ivan004": "pbkdf2_sha256$200000$219da0518d3885a2673f72c75cbb7480$e234c02f449c64e62910b0a009068fdf36e341b292a3291e6d60ec737ac1b0be",
}
