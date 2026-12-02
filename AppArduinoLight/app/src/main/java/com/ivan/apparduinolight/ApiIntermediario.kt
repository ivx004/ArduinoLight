package com.ivan.apparduinolight

import org.json.JSONObject
import java.net.URL
import javax.net.ssl.HttpsURLConnection

/** Error HTTP que respondió el intermediario: 401, 422, 502, 504... */
class ErrorHttp(val codigo: Int) : Exception("HTTP $codigo")

/**
 * Habla SOLO con el intermediario y siempre por HTTPS (puerto 8443).
 * La app no conoce la IP de la tarjeta ni el token del grupo: eso se queda en el intermediario.
 * Estas funciones esperan la respuesta de la red: se llaman dentro de withContext(Dispatchers.IO).
 */
class ApiIntermediario(ip: String) {
    private val base = "https://$ip:8443"

    /** POST /login: entrega usuario y clave, recibe el token de sesión. */
    fun login(usuario: String, clave: String): String {
        val cuerpo = JSONObject().put("usuario", usuario).put("clave", clave)
        return pedir("POST", "/login", null, cuerpo).getString("token")
    }

    /** GET /luz: true si la luz está encendida. */
    fun estado(token: String): Boolean =
        pedir("GET", "/luz", token, null).getBoolean("encendida")

    /** POST /luz {"encender": true | false}: devuelve el nuevo estado. */
    fun cambiarLuz(token: String, encender: Boolean): Boolean {
        val cuerpo = JSONObject().put("encender", encender)
        return pedir("POST", "/luz", token, cuerpo).getBoolean("encendida")
    }

    /** POST /logout: el intermediario borra la sesión. */
    fun logout(token: String) {
        pedir("POST", "/logout", token, null)
    }

    private fun pedir(metodo: String, ruta: String, token: String?, cuerpo: JSONObject?): JSONObject {
        val conexion = URL(base + ruta).openConnection() as HttpsURLConnection
        try {
            conexion.requestMethod = metodo
            conexion.connectTimeout = 5000
            conexion.readTimeout = 8000
            conexion.setRequestProperty("Accept", "application/json")
            if (token != null) {
                conexion.setRequestProperty("Authorization", "Bearer $token")
            }
            if (cuerpo != null) {
                conexion.doOutput = true
                conexion.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                conexion.outputStream.use { it.write(cuerpo.toString().toByteArray()) }
            }
            val codigo = conexion.responseCode
            if (codigo !in 200..299) throw ErrorHttp(codigo)
            val texto = conexion.inputStream.bufferedReader().use { it.readText() }
            return JSONObject(texto)
        } finally {
            conexion.disconnect()
        }
    }
}
