# Referencia de la API
 
Documento de **consulta**: describe qué hace cada ruta, sin explicar por qué se diseñó así (eso está en [Arquitectura](arquitectura.md)). Para probar las rutas de forma interactiva, abre `/docs` con el backend arrancado.
 
- **URL base en local:** `http://127.0.0.1:8000`
- **Formato:** JSON
- **Autenticación:** las rutas `/admin/...` exigen la contraseña de administrador (ver [Autenticación](#autenticación)); el resto son públicas
 
## Resumen de rutas
 
| Método | Ruta | Descripción |
|---|---|---|
| POST | `/palabras` | Registra una palabra: al historial si es conocida, a la cola de pendientes si no |
| GET | `/conteo` | Cuenta las repeticiones por palabra y sentimiento |
| GET | `/salud` | Comprueba que la API está viva |
| GET 🔒 | `/admin/listapalabras` | Lista los registros del historial |
| POST 🔒 | `/admin/pendientes/procesar` | Fuerza una ronda de análisis de la cola (el temporizador ya lo hace cada minuto) |
| GET 🔒 | `/admin/revision` | Lista las palabras `no_emocion` que esperan revisión |
| POST 🔒 | `/admin/revision/clasificar` | Pasa una palabra en revisión al historial con el sentimiento elegido |
| POST 🔒 | `/admin/revision/eliminar` | Borra de la cola una palabra en revisión |

🔒 = requiere la contraseña de administrador.

## Autenticación

Las rutas `/admin/...` esperan la contraseña en la cabecera `X-Admin-Password`. Se compara con la variable `ADMIN_PASSWORD` del `.env`.

```bash
curl -H "X-Admin-Password: tu_contraseña" http://127.0.0.1:8000/admin/revision
```

En `/docs`, pulsa **Authorize** y escríbela una vez.

Errores comunes a todas las rutas `/admin/...`:

| Código | Cuándo ocurre |
|---|---|
| 401 | Falta la cabecera o la contraseña no es correcta |
| 503 | `ADMIN_PASSWORD` no está configurada en el servidor |
 
## Modelo de datos
 
Cada registro tiene tres campos, tanto en el historial como en la cola:
 
| Campo | Tipo | Descripción |
|---|---|---|
| `palabra` | texto | Palabra tal como la envió el cliente (sin normalizar: `Agobiado` y `agobiado` se guardan distintas) |
| `sentimiento` | texto | Ver la tabla siguiente |
| `fecha` | texto (ISO 8601) | Fecha y hora del envío, sin zona horaria. La pone el servidor, salvo que el cliente la envíe (reenvíos del frontend), y se conserva al pasar de la cola al historial |
 
Valores de `sentimiento`:
 
| Valor | Dónde aparece | Significado |
|---|---|---|
| `positivo`, `neutro`, `negativo` | Historial (`palabras.jsonl`) | Palabra clasificada |
| `pendiente` | Cola (`pendientes.jsonl`) | Espera a que la IA la analice |
| `no_emocion` | Cola (`pendientes.jsonl`) | La IA dice que no describe un estado de ánimo; espera revisión humana |
 
> En el historial pueden quedar registros antiguos con `pendiente`, guardados antes de que existiera la cola.
 
## POST /palabras
 
Registra una palabra. Normalmente el cliente solo envía la palabra: el sentimiento lo calcula siempre el servidor, y la fecha también si no se indica. Esta ruta **no llama a la IA**: solo consulta el diccionario de emociones conocidas.
 
**Cuerpo de la petición**
 
| Campo | Tipo | Obligatorio | Restricciones |
|---|---|---|---|
| `palabra` | texto | Sí | Entre 1 y 30 caracteres |
| `fecha` | texto (ISO 8601) | No | Sin zona horaria. Si falta, se usa la hora del servidor; si es futura, se cambia por la actual |
 
```json
{ "palabra": "motivado" }
```

Reenvío de una palabra que no se pudo enviar en su momento:

```json
{ "palabra": "motivado", "fecha": "2026-12-20T10:00:00" }
```
 
**Respuesta 200 — palabra conocida** (se guarda en el historial)
 
```json
{ "palabra": "motivado", "sentimiento": "positivo", "fecha": "2026-11-23T09:26:19" }
```
 
**Respuesta 200 — palabra desconocida** (se guarda en la cola)
 
```json
{ "palabra": "nervioso", "sentimiento": "pendiente", "fecha": "2026-12-14T20:14:28" }
```
 
**Errores**
 
| Código | Cuándo ocurre |
|---|---|
| 422 | El cuerpo no cumple las restricciones (por ejemplo, `palabra` vacía o de más de 30 caracteres, o `fecha` con formato incorrecto o con zona horaria) |
 
## GET /admin/listapalabras
 
Devuelve los registros del **historial**, en el orden en que se escribieron. No incluye la cola de pendientes.
 
**Parámetros de consulta**
 
| Parámetro | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `dia` | texto `AAAA-MM-DD` | No | Devuelve solo los registros de ese día |
 
**Respuesta 200**
 
```json
[
  { "palabra": "alegre", "sentimiento": "positivo", "fecha": "2026-11-08T11:59:04" },
  { "palabra": "cansado", "sentimiento": "negativo", "fecha": "2026-11-08T12:47:48" }
]
```
 
Si el fichero no existe todavía, devuelve una lista vacía (`[]`).
 
## GET /conteo
 
Agrupa los registros del historial por pareja (`palabra`, `sentimiento`) y ordena el resultado de más a menos repetida. Es la ruta que usa la página **Nube**: sin `dia` en la vista General y con `dia` en Hoy y Otro día.
 
**Parámetros de consulta**
 
| Parámetro | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `dia` | texto `AAAA-MM-DD` | No | Cuenta solo los registros de ese día |
 
**Respuesta 200**
 
| Campo | Tipo | Descripción |
|---|---|---|
| `palabra` | texto | La palabra |
| `sentimiento` | texto | Su sentimiento |
| `cantidad` | entero | Cuántas veces se ha registrado esa pareja |
| `fecha` | texto | Fecha del último registro de esa pareja |
 
```json
[
  { "palabra": "motivado", "sentimiento": "positivo", "cantidad": 8, "fecha": "2026-11-23T09:26:21" },
  { "palabra": "tranquilo", "sentimiento": "positivo", "cantidad": 3, "fecha": "2026-11-23T09:30:35" }
]
```
 
## GET /salud
 
Comprueba que la API responde y cuenta los registros del historial (no cuenta la cola). Sirve para comprobar el servicio a mano o con una herramienta de monitorización; el frontend no la usa.
 
**Respuesta 200**
 
```json
{ "estado": "ok", "total_registros": 18 }
```
 
## POST /admin/pendientes/procesar
 
Hace **una ronda** de análisis de la cola. No hace falta llamarla en el uso normal: el backend ejecuta esta misma ronda automáticamente cada 60 segundos. Sirve para forzarla en pruebas sin esperar al minuto.
 
Pasos de la ronda:
 
1. Toma los registros con sentimiento `pendiente` (ignora los `no_emocion`).
2. Saca las palabras distintas, en orden de llegada, hasta un máximo de **15** (límite por minuto de la cuota de Gemini). Si una palabra se repite, se llama a la IA una sola vez.
3. Según la respuesta de la IA:
   - `positivo` / `neutro` / `negativo` → todos los registros de esa palabra pasan al historial con su fecha original y salen de la cola.
   - `no_emocion` → se quedan en la cola marcados como `no_emocion`.
   - Error de la IA → la ronda se detiene y lo que falte se queda `pendiente` para la siguiente.
   - Cualquier otra respuesta → el registro se queda `pendiente` y se vuelve a preguntar en la siguiente ronda.
 
No recibe cuerpo ni parámetros.
 
**Respuesta 200**
 
| Campo | Tipo | Descripción |
|---|---|---|
| `analizadas` | entero | Palabras distintas que la IA llegó a responder |
| `movidas` | entero | Registros que pasaron de la cola al historial |
| `revision_manual` | entero | Registros que quedaron como `no_emocion` |
 
```json
{ "analizadas": 3, "movidas": 2, "revision_manual": 1 }
```
 
Si no hay nada pendiente, devuelve `{ "analizadas": 0, "movidas": 0, "revision_manual": 0 }`.
 
## GET /admin/revision

Devuelve las palabras de la cola marcadas como `no_emocion`, agrupadas y ordenadas de más a menos repetida. No incluye las `pendiente`. No recibe parámetros.

**Respuesta 200**

| Campo | Tipo | Descripción |
|---|---|---|
| `palabra` | texto | La palabra |
| `cantidad` | entero | Cuántas veces está en la cola |

```json
[
  { "palabra": "asdasdasd", "cantidad": 4 },
  { "palabra": "teclado", "cantidad": 2 }
]
```

Si no hay nada que revisar, devuelve una lista vacía (`[]`).

## POST /admin/revision/clasificar

Pasa al historial **todos** los registros `no_emocion` de esa palabra, con el sentimiento elegido y su fecha original, y los quita de la cola.

**Cuerpo de la petición**

| Campo | Tipo | Obligatorio | Restricciones |
|---|---|---|---|
| `palabra` | texto | Sí | Entre 1 y 30 caracteres, escrita igual que en la lista |
| `sentimiento` | texto | Sí | `positivo`, `neutro` o `negativo` |

```json
{ "palabra": "teclado", "sentimiento": "neutro" }
```

**Respuesta 200:** cuántos registros se han movido.

```json
{ "movidos": 2 }
```

**Errores**

| Código | Cuándo ocurre |
|---|---|
| 404 | Esa palabra no está en revisión |
| 422 | El cuerpo no cumple las restricciones (por ejemplo, otro `sentimiento`) |

## POST /admin/revision/eliminar

Borra de la cola **todos** los registros `no_emocion` de esa palabra. No se puede deshacer.

**Cuerpo de la petición**

| Campo | Tipo | Obligatorio | Restricciones |
|---|---|---|---|
| `palabra` | texto | Sí | Entre 1 y 30 caracteres, escrita igual que en la lista |

```json
{ "palabra": "asdasdasd" }
```

**Respuesta 200:** cuántos registros se han borrado.

```json
{ "eliminados": 4 }
```

**Errores**

| Código | Cuándo ocurre |
|---|---|
| 404 | Esa palabra no está en revisión |
| 422 | El cuerpo no cumple las restricciones |

## Emociones conocidas
 
Estas palabras se clasifican al instante en `POST /palabras`. Cualquier otra va a la cola de pendientes.
 
| Sentimiento | Palabras |
|---|---|
| `positivo` | alegre, tranquilo, motivado, orgulloso |
| `neutro` | indiferente, chill |
| `negativo` | agobiado, triste, cansado, enfadado |
 
La comparación ignora mayúsculas, espacios sobrantes y tildes (la `ñ` se respeta). Por ejemplo, `" Tranquilo "` se reconoce como `tranquilo`.
 