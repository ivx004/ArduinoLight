"""Crea el certificado HTTPS del intermediario. Funciona igual en Windows y en Mac.

Uso:
  python crear_certificado.py                 usa la IP de este PC en la red actual
  python crear_certificado.py 192.168.43.20   usa la IP que indiques

Crea dos archivos:
  key.pem   llave PRIVADA: se queda en este PC. Nunca se comparte ni se sube a un repositorio.
  cert.pem  certificado PÚBLICO: dice "soy el intermediario de la IP tal". Se copia a la app
            como app/src/main/res/raw/intermediario_cert.pem para que la app confíe solo en él.

Si la IP de tu PC cambia (otra red, otro hotspot), vuelve a crear el certificado
y vuelve a copiar cert.pem a la app.
"""
import datetime
import hashlib
import ipaddress
import os
import shutil
import socket
import sys

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

os.chdir(os.path.dirname(os.path.abspath(__file__)))   # crea los archivos junto a este script


def ip_de_este_pc() -> str:
    """IP con la que este PC sale a la red (no envía nada: solo elige la interfaz)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if len(sys.argv) > 1:
    texto_ip = sys.argv[1]
else:
    texto_ip = ip_de_este_pc()
    respuesta = input(f"IP de este PC en la red actual: {texto_ip}\n"
                      f"Presiona Enter para usarla, o escribe otra IP: ").strip()
    texto_ip = respuesta or texto_ip

try:
    ip = ipaddress.ip_address(texto_ip)
except ValueError:
    sys.exit(f"'{texto_ip}' no es una IP válida. Ejemplo: python crear_certificado.py 192.168.43.20")

# 1. Par de llaves: la privada firma, la pública va dentro del certificado
llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)

# 2. Certificado autofirmado: el intermediario se firma a sí mismo
nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Intermediario Luz Segura")])
ahora = datetime.datetime.now(datetime.timezone.utc)
certificado = (
    x509.CertificateBuilder()
    .subject_name(nombre)
    .issuer_name(nombre)                                   # emisor = sujeto: autofirmado
    .public_key(llave.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(ahora - datetime.timedelta(minutes=5))
    .not_valid_after(ahora + datetime.timedelta(days=365))
    # Para qué IP es válido. La app rechaza la conexión si la IP no está aquí.
    .add_extension(x509.SubjectAlternativeName([
        x509.IPAddress(ip),
        x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
        x509.DNSName("localhost"),
    ]), critical=False)
    .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
    .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=True, key_cert_sign=True,
                                 content_commitment=False, data_encipherment=False, key_agreement=False,
                                 crl_sign=False, encipher_only=False, decipher_only=False), critical=True)
    .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
    .sign(llave, hashes.SHA256())
)

# 3. Guardar los dos archivos
with open("key.pem", "wb") as archivo:
    archivo.write(llave.private_bytes(serialization.Encoding.PEM,
                                      serialization.PrivateFormat.TraditionalOpenSSL,
                                      serialization.NoEncryption()))
try:
    os.chmod("key.pem", 0o600)   # en Mac y Linux: solo tu usuario puede leer la llave privada
except OSError:
    pass
with open("cert.pem", "wb") as archivo:
    archivo.write(certificado.public_bytes(serialization.Encoding.PEM))

# 4. Opcional: copiarlo directo a la app (RUTA_CERT_APP en config.py)
destino_app = ""
try:
    sys.path.insert(0, os.getcwd())
    import config
    ruta = getattr(config, "RUTA_CERT_APP", "")
    if ruta:
        if os.path.isdir(ruta):
            destino_app = os.path.join(ruta, "intermediario_cert.pem")
            shutil.copyfile("cert.pem", destino_app)
        else:
            print(f"Aviso: RUTA_CERT_APP no existe: {ruta}")
except ImportError:
    pass

huella = hashlib.sha256(certificado.public_bytes(serialization.Encoding.DER)).hexdigest().upper()
copia = (f"ya se copió a la app:\n            {destino_app}" if destino_app else
         "cópialo a la app como\n            app/src/main/res/raw/intermediario_cert.pem")
print(f"""
Listo. Certificado para la IP {ip}, válido por 365 días.
  key.pem   llave privada: NO la compartas
  cert.pem  certificado público: {copia}
Huella SHA-256 (identifica a este certificado):
  {':'.join(huella[i:i + 2] for i in range(0, 16, 2))}...
Si el intermediario estaba corriendo, reinícialo (Ctrl+C y python iniciar.py)
y vuelve a ejecutar la app desde Android Studio.
""")
