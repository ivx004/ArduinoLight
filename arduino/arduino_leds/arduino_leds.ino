#include "WiFiS3.h"
#include "arduino_secrets.h"

const char ssid[]  = WIFI_SSID;
const char pass[]  = WIFI_CLAVE;
const char TOKEN[] = TOKEN_GRUPO;

// ====== PINES ======
const int PIN_ROJO = 9;    // prende cuando está APAGADO
const int PIN_AZUL = 10;   // prende cuando está ENCENDIDO

bool encendido = false;
WiFiServer server(80);

void aplicarEstado() {
  digitalWrite(PIN_AZUL, encendido ? HIGH : LOW);
  digitalWrite(PIN_ROJO, encendido ? LOW : HIGH);
}

void destello(int veces, int ms) {
  for (int i = 0; i < veces; i++) {
    digitalWrite(PIN_AZUL, HIGH);
    delay(ms);
    digitalWrite(PIN_AZUL, LOW);
    delay(ms);
  }
}

void responder(WiFiClient &client, int codigo, const char *txt,
               const char *tipo, const String &cuerpo) {
  client.print("HTTP/1.1 ");
  client.print(codigo);
  client.print(" ");
  client.println(txt);
  client.print("Content-Type: ");
  client.println(tipo);
  client.println("Connection: close");
  client.println();
  client.println(cuerpo);
}

String leerLinea(WiFiClient &client) {
  String s = client.readStringUntil('\n');
  s.trim();
  return s;
}

void setup() {
  Serial.begin(9600);
  pinMode(PIN_ROJO, OUTPUT);
  pinMode(PIN_AZUL, OUTPUT);
  aplicarEstado();   // al iniciar: rojo prendido (apagado)

  Serial.print("Conectando a ");
  Serial.println(ssid);

  while (WiFi.begin(ssid, pass) != WL_CONNECTED) {
    Serial.print(".");
    destello(5, 150);
    delay(1000);
  }

  Serial.println("\nConectado!");
  Serial.print("IP de la tarjeta: ");
  Serial.println(WiFi.localIP());

  destello(3, 500);   // 3 parpadeos lentos = conectado
  server.begin();
  aplicarEstado();
}

void loop() {
  WiFiClient client = server.available();
  if (!client) return;
  client.setTimeout(1500);

  String peticion = leerLinea(client);

  String tokenRecibido = "";
  int largo = 0;
  while (client.connected()) {
    String h = leerLinea(client);
    if (h.length() == 0) break;
    String minus = h;
    minus.toLowerCase();
    if (minus.startsWith("x-token:")) {
      tokenRecibido = h.substring(8);
      tokenRecibido.trim();
    } else if (minus.startsWith("content-length:")) {
      largo = minus.substring(15).toInt();
    }
  }

  String cuerpo = "";
  while (largo > 0 && client.available()) {
    cuerpo += (char)client.read();
    largo--;
    if (cuerpo.length() > 200) break;
  }

  Serial.println("---- Llego ----");
  Serial.println(peticion);
  if (cuerpo.length()) Serial.println("Cuerpo: " + cuerpo);

  String p = peticion;
  p.toUpperCase();
  int fin = p.indexOf(" HTTP");
  if (fin > 0) p = p.substring(0, fin);
  String c = cuerpo;
  c.toUpperCase();

  bool quiereOn  = p.indexOf("/ON") >= 0 || p.indexOf("ESTADO=1") >= 0 ||
                   c.indexOf("TRUE") >= 0;
  bool quiereOff = p.indexOf("/OFF") >= 0 || p.indexOf("ESTADO=0") >= 0 ||
                   c.indexOf("FALSE") >= 0;

  // /luz (cambiar) y /estado (consultar) son las rutas del intermediario
  if (p.indexOf("/LUZ") >= 0 || p.indexOf("/ESTADO") >= 0) {
    if (tokenRecibido != TOKEN) {
      Serial.println("Token incorrecto: " + tokenRecibido);
      responder(client, 401, "Unauthorized", "application/json",
                "{\"error\":\"token invalido\"}");
    } else {
      if (quiereOff) encendido = false;
      else if (quiereOn) encendido = true;
      responder(client, 200, "OK", "application/json",
                encendido ? "{\"encendida\":true}" : "{\"encendida\":false}");
    }
  } else if (quiereOff) {
    encendido = false;
    responder(client, 200, "OK", "text/plain", "APAGADO");
  } else if (quiereOn) {
    encendido = true;
    responder(client, 200, "OK", "text/plain", "ENCENDIDO");
  } else {
    Serial.println("Ruta desconocida");
    responder(client, 404, "Not Found", "text/plain", "no existe");
  }

  aplicarEstado();
  Serial.print("Estado: ");
  Serial.println(encendido ? "ENCENDIDO (azul)" : "APAGADO (rojo)");
  client.stop();
}