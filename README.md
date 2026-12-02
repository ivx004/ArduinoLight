# Luz Segura IoT

App Android → intermediario FastAPI con HTTPS → Arduino UNO R4 WiFi.

Código resuelto de la clase de **Aplicaciones Móviles para IoT (TI3V42)**, INACAP Coyhaique:
una app Android enciende y apaga una luz conectada a la tarjeta, sin hablar nunca directo con ella.
Todo pasa por un intermediario que corre en el PC y que se encarga de la seguridad.

```
App Android (celular) ──HTTPS + login──▶ Intermediario FastAPI (PC) ──HTTP + token del grupo──▶ UNO R4 WiFi (luz)
                      todo dentro de la red del hotspot del celular (2,4 GHz)
```

| Pieza | Dónde corre | Qué hace | Cómo se protege |
|---|---|---|---|
| App Android | Celular | Pide usuario y clave y envía las órdenes | Solo HTTPS y confía solo en el certificado del intermediario |
| Intermediario | PC | Autentica, valida, reenvía a la tarjeta y registra | Certificado propio, token de sesión que vence, validación con Pydantic |
| Tarjeta | UNO R4 WiFi | Enciende o apaga la luz del pin 13 | Solo obedece órdenes con el token de un grupo |

## Estructura

| Carpeta | Contenido |
|---|---|
| `intermediario/` | FastAPI (`main.py`), certificado (`crear_certificado.py`), usuarios (`crear_usuario.py`), arranque con HTTPS (`iniciar.py`) y una tarjeta simulada |
| `app-android/` | Proyecto de Android Studio (Kotlin, Jetpack Compose), sin dependencias extra |
| `arduino/LuzSegura/` | Sketch de la UNO R4 WiFi y plantilla de sus secretos |

## Requisitos

- Python 3.10 o superior.
- Android Studio y un celular Android (o el emulador).
- Arduino IDE con la placa **Arduino UNO R4 WiFi** y la biblioteca **ArduinoGraphics**.
- Un celular con datos móviles que haga de hotspot en **2,4 GHz**: la tarjeta no ve redes de 5 GHz.

## Puesta en marcha

### 1. La red

Conecta el PC al hotspot del celular y anota su IP: `ipconfig` en Windows ("Dirección IPv4"),
`ipconfig getifaddr en0` en Mac. En Windows, marca esa red como privada y permite Python en el firewall.

### 2. El intermediario

En la carpeta `intermediario`, sin activar el entorno virtual:

| Paso | Windows | Mac |
|---|---|---|
| Entorno | `py -m venv .venv` | `python3 -m venv .venv` |
| Instalar | `.venv\Scripts\python -m pip install -r requirements.txt` | `.venv/bin/python -m pip install -r requirements.txt` |
| Configurar | `copy config_ejemplo.py config.py` | `cp config_ejemplo.py config.py` |
| Certificado | `.venv\Scripts\python crear_certificado.py` | `.venv/bin/python crear_certificado.py` |
| Tu usuario | `.venv\Scripts\python crear_usuario.py` | `.venv/bin/python crear_usuario.py` |
| Tarjeta simulada | `.venv\Scripts\python tarjeta_simulada.py` | `.venv/bin/python tarjeta_simulada.py` |
| Intermediario | `.venv\Scripts\python iniciar.py` | `.venv/bin/python iniciar.py` |

`crear_certificado.py` crea `key.pem` (llave privada, nunca se comparte) y `cert.pem` (certificado público
con la IP del PC). Si la IP cambia, vuelve a crearlo. Con `RUTA_CERT_APP` en `config.py`, el script copia
el certificado nuevo directo a la app.

Usuario de prueba: `grupo` / `Luz-Segura-2026`. Crea el tuyo con `crear_usuario.py` y borra el de prueba.

### 3. Probar sin la app

Con la tarjeta simulada y el intermediario corriendo, abre `https://127.0.0.1:8443/docs`. El aviso
"la conexión no es privada" es normal: el certificado es autofirmado.

1. `POST /login` con `{"usuario": "grupo", "clave": "Luz-Segura-2026"}` y copia el token.
2. **Authorize** y pega el token.
3. `POST /luz` con `{"encender": true}`: la tarjeta simulada muestra `[ LUZ ENCENDIDA ]`.

### 4. La app Android

1. Copia `intermediario/cert.pem` a `app-android/app/src/main/res/raw/intermediario_cert.pem`.
   El certificado que trae el repositorio es solo de muestra.
2. Abre `app-android` en Android Studio y ejecútala.
3. Escribe la IP del PC, el usuario y la clave.

### 5. La tarjeta

1. En `arduino/LuzSegura`, copia `arduino_secrets_ejemplo.h` como `arduino_secrets.h` y completa
   el nombre y la clave del hotspot y los tokens de los grupos.
2. Carga `LuzSegura.ino` en la UNO R4 WiFi.
3. La matriz LED muestra `...` mientras busca el hotspot, desplaza su IP al conectarse y deja fijo el último número.
4. En `config.py` del intermediario, pon `ARDUINO_URL` con la IP de la tarjeta y `TOKEN_TARJETA` con el token de tu grupo.

## Endpoints

| Endpoint | Dónde | Exige | Responde |
|---|---|---|---|
| `POST /login` | Intermediario | Usuario y clave | 200 con el token, 401 |
| `GET /luz` | Intermediario | Token | 200 `{"encendida": false}`, 401, 504 |
| `POST /luz` | Intermediario | Token y `{"encender": true}` | 200, 401, 422, 502, 504 |
| `POST /logout` | Intermediario | Token | 200, 401 |
| `GET /estado` | Tarjeta | `X-Token` de un grupo | 200, 401 |
| `GET /luz?estado=1` | Tarjeta | `X-Token` de un grupo | 200, 400, 401 |

## Seguridad implementada

- **HTTPS con certificado propio** entre la app y el intermediario; la app bloquea HTTP y confía solo en ese certificado.
- **Login con claves guardadas como hash** (PBKDF2) y **token de sesión que vence**.
- **Validación estricta** con Pydantic: solo `{"encender": true | false}`; lo demás responde 422.
- **El token de la tarjeta vive solo en el intermediario**: la app nunca lo ve.
- **Tokens por grupo** en la tarjeta: se sabe quién encendió la luz y se puede revocar a un grupo.
- **Registro** en `registro.log` de cada login, intento fallido y cambio de la luz.
- **Secretos fuera del repositorio**: `config.py`, `key.pem`, `cert.pem` y `arduino_secrets.h` están en `.gitignore`.

## Pruebas de seguridad

| Prueba | Resultado esperado |
|---|---|
| Cambiar `https` por `http` en `ApiIntermediario.kt` | Android no deja conectar |
| Crear otro certificado sin copiarlo a la app | La app rechaza el certificado |
| `POST /luz` sin token | 401 |
| `POST /luz` con `{"encender": 1}` | 422 y la luz no cambia |
| Token de grupo incorrecto en `config.py` | 502: la tarjeta rechaza la orden |

## Problemas frecuentes

| Síntoma | Solución |
|---|---|
| Windows: "running scripts is disabled" | No actives el entorno: usa `.venv\Scripts\python ...` |
| La app dice "Certificado rechazado" | La IP del PC cambió o la app tiene un certificado viejo: créalo y cópialo de nuevo |
| `iniciar.py` muestra ATENCIÓN | El certificado no tiene la IP actual del PC |
| 504 | El intermediario no llega a la tarjeta: revisa `ARDUINO_URL` |
| La matriz se queda en `...` | Hotspot en 5 GHz, o nombre y clave distintos a los de `arduino_secrets.h` |
