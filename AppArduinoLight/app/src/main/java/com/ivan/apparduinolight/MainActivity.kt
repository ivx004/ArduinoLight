package com.ivan.apparduinolight

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONException
import java.io.IOException
import java.net.SocketTimeoutException
import javax.net.ssl.SSLException

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            MaterialTheme {
                Scaffold { relleno ->
                    PantallaLuz(Modifier.padding(relleno))
                }
            }
        }
    }
}

private val IP_VALIDA = Regex("^((25[0-5]|2[0-4]\\d|1?\\d?\\d)\\.){3}(25[0-5]|2[0-4]\\d|1?\\d?\\d)$")

@Composable
fun PantallaLuz(modifier: Modifier = Modifier) {
    var ip by rememberSaveable { mutableStateOf("192.168.") }
    var usuario by rememberSaveable { mutableStateOf("") }
    var clave by remember { mutableStateOf("") }
    var token by rememberSaveable { mutableStateOf<String?>(null) }
    var encendida by rememberSaveable { mutableStateOf(false) }
    var ocupado by remember { mutableStateOf(false) }
    var mensaje by remember { mutableStateOf<String?>(null) }
    val alcance = rememberCoroutineScope()

    fun ejecutar(accion: suspend (ApiIntermediario) -> Unit) {
        if (ocupado) return
        if (!IP_VALIDA.matches(ip.trim())) {
            mensaje = "La IP no es válida. Ejemplo: 192.168.43.20"
            return
        }
        val api = ApiIntermediario(ip.trim())
        alcance.launch {
            ocupado = true
            mensaje = null
            try {
                accion(api)
            } catch (e: ErrorHttp) {
                mensaje = when (e.codigo) {
                    401 -> if (token == null) "Usuario o clave incorrectos" else "Tu sesión venció: entra de nuevo"
                    422 -> "El intermediario rechazó el dato enviado"
                    502 -> "La tarjeta rechazó la orden: revisa el token del grupo"
                    504 -> "La tarjeta no responde: ¿está conectada a tu hotspot?"
                    else -> "Error ${e.codigo} del intermediario"
                }
                if (e.codigo == 401) token = null
            } catch (e: SSLException) {
                mensaje = "Certificado rechazado: no es el de tu intermediario o tu IP cambió"
            } catch (e: SocketTimeoutException) {
                mensaje = "El intermediario no respondió a tiempo"
            } catch (e: IOException) {
                mensaje = "Sin conexión con el intermediario: revisa la IP, el hotspot y el firewall"
            } catch (e: JSONException) {
                mensaje = "Respuesta inesperada del intermediario"
            } finally {
                ocupado = false
            }
        }
    }

    Column(
        modifier = modifier
            .fillMaxSize()
            .padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Text("Luz Segura", style = MaterialTheme.typography.headlineMedium)
        val sesion = token
        if (sesion == null) {
            // ---------- 1. Iniciar sesión ----------
            Text("Conéctate a tu intermediario por HTTPS", style = MaterialTheme.typography.bodyMedium)
            OutlinedTextField(
                value = ip,
                onValueChange = { ip = it.take(15) },
                label = { Text("IP del intermediario (tu PC)") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri),
                modifier = Modifier.fillMaxWidth()
            )
            OutlinedTextField(
                value = usuario,
                onValueChange = { usuario = it.take(32) },
                label = { Text("Usuario") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )
            OutlinedTextField(
                value = clave,
                onValueChange = { clave = it.take(64) },
                label = { Text("Clave") },
                singleLine = true,
                visualTransformation = PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                modifier = Modifier.fillMaxWidth()
            )
            Button(
                onClick = {
                    ejecutar { api ->
                        val nuevo = withContext(Dispatchers.IO) { api.login(usuario.trim(), clave) }
                        clave = ""
                        token = nuevo
                        encendida = withContext(Dispatchers.IO) { api.estado(nuevo) }
                    }
                },
                enabled = !ocupado,
                modifier = Modifier.fillMaxWidth()
            ) { Text(if (ocupado) "Conectando..." else "Entrar") }
            Text("Se conectará a https://${ip.trim()}:8443", style = MaterialTheme.typography.bodySmall)
        } else {
            // ---------- 2. Controlar la luz ----------
            Text("Conectado a ${ip.trim()} como $usuario", style = MaterialTheme.typography.bodyMedium)
            Box(
                modifier = Modifier
                    .size(160.dp)
                    .clip(CircleShape)
                    .background(if (encendida) Color(0xFFFFD54F) else Color(0xFFBDBDBD))
                    .align(Alignment.CenterHorizontally)
            )
            Text(
                if (encendida) "Luz encendida" else "Luz apagada",
                style = MaterialTheme.typography.titleLarge,
                modifier = Modifier.align(Alignment.CenterHorizontally)
            )
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp), modifier = Modifier.fillMaxWidth()) {
                Button(
                    onClick = { ejecutar { api -> encendida = withContext(Dispatchers.IO) { api.cambiarLuz(sesion, true) } } },
                    enabled = !ocupado,
                    modifier = Modifier.weight(1f)
                ) { Text("Encender") }
                OutlinedButton(
                    onClick = { ejecutar { api -> encendida = withContext(Dispatchers.IO) { api.cambiarLuz(sesion, false) } } },
                    enabled = !ocupado,
                    modifier = Modifier.weight(1f)
                ) { Text("Apagar") }
            }
            TextButton(
                onClick = { ejecutar { api -> encendida = withContext(Dispatchers.IO) { api.estado(sesion) } } },
                enabled = !ocupado,
                modifier = Modifier.align(Alignment.CenterHorizontally)
            ) { Text("Actualizar estado") }
            TextButton(
                onClick = {
                    val api = ApiIntermediario(ip.trim())
                    token = null
                    alcance.launch { runCatching { withContext(Dispatchers.IO) { api.logout(sesion) } } }
                },
                modifier = Modifier.align(Alignment.CenterHorizontally)
            ) { Text("Cerrar sesión") }
        }
        mensaje?.let { Text(it, color = MaterialTheme.colorScheme.error) }
    }
}
