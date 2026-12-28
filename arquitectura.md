# Arquitectura y decisiones de diseño

Documento de **explicación**: cuenta cómo encajan las piezas y por qué se tomaron ciertas decisiones. Para consultar rutas y formatos, ve a la [Referencia de la API](referencia-api.md).

## Visión general

```text
Navegador ──► Streamlit (frontend, :8501) ──HTTP/JSON──► FastAPI (backend, :8000)
                                                              │   + temporizador (cada 60 s)
                                                              │
                                   ┌──────────────────────────┼──────────────────────────┐
                                   ▼                          ▼                          ▼
                         utils/analizador.py      utils/gestor_pendientes.py   utils/conteo_palabras.py
                         (diccionario)                        │                          │
                                   │                          ▼                          │
                                   │              utils/clasificador_ia.py ──► Gemini    │
                                   ▼                          ▼                          ▼
                               repository  ──►  database/palabras.jsonl   (historial)
                                           ──►  database/pendientes.jsonl (cola)
```

Si la API no responde, el frontend guarda las palabras en su propio fichero, `frontend/datos/sin_enviar.jsonl`, hasta que pueda enviarlas.

## Qué pasa cuando un alumno envía una palabra

1. El alumno elige una emoción o escribe una palabra en `views/registro.py`.
2. El frontend llama a `enviar_palabra()` (`utils/envio_palabras.py`), que hace `POST /palabras` con `{"palabra": "..."}`. Si la API no responde, ver [Qué pasa si la API no está disponible](#qué-pasa-si-la-api-no-está-disponible).
3. FastAPI valida el cuerpo con el modelo `EntradaConFecha` de `schemas/` (palabra de 1 a 30 caracteres y fecha opcional).
4. `main.py` llama a `clasificar()`, que normaliza la palabra **solo para compararla** y la busca en el diccionario de 10 emociones. La palabra se guarda tal como llegó (ver [Limitaciones conocidas](#limitaciones-conocidas)).
5. `main.py` decide dónde se guarda:
   - Si es conocida → `repo.guardar()` añade una línea a `palabras.jsonl` (historial).
   - Si no → `repo_pendientes.guardar()` la añade a `pendientes.jsonl` (cola) con sentimiento `pendiente`. Este valor se escribe fijo en `main.py`, no se copia de lo que devuelva `clasificar()`: así ningún valor inesperado (como `null`) puede dejar un registro atascado en la cola.
6. La API responde al momento con el registro guardado. El alumno **nunca espera a la IA**.

## Qué pasa si la API no está disponible

```text
enviar_palabra() ──► "ok"            → se da las gracias al alumno
                 ──► "rechazada"     → la API responde 422: se pide otra palabra
                 ──► "sin_servicio"  → guardar_sin_enviar() ──► frontend/datos/sin_enviar.jsonl
                                                                        │
alguien abre o usa el Cuestionario ──► reenviar_guardadas() ◄───────────┘
                                             │
                                             └──► POST /palabras con la fecha original
```

1. Si no hay conexión, se agota el tiempo de espera (5 segundos) o la API responde con un error distinto de 422, la palabra se guarda en `sin_enviar.jsonl` con la fecha y hora del momento. El alumno ve que su respuesta está guardada.
2. Cada vez que se ejecuta `views/registro.py`, `reenviar_guardadas()` intenta enviar lo que haya en el fichero, en orden.
3. Si un envío falla porque la API sigue caída, se detiene y conserva esa palabra y las siguientes. Si la API rechaza una palabra con 422, se descarta: reintentarla daría siempre el mismo resultado y bloquearía al resto.
4. Cuando no queda ninguna, el fichero se borra.

No hay que confundir los dos ficheros de espera: `sin_enviar.jsonl` (frontend) espera a que vuelva **la API**; `pendientes.jsonl` (backend) espera a **la IA o a una persona**.

## Qué pasa con las palabras pendientes

1. El temporizador del backend llama a `procesar_pendientes()` cada 60 segundos. También se puede forzar una ronda con `POST /admin/pendientes/procesar`.
2. `procesar_pendientes()` lee la cola y se queda con los registros `pendiente`.
3. Saca hasta 15 palabras distintas y pregunta a Gemini por cada una con `clasificador_IA()`.
4. Las clasificadas se **guardan primero en el historial** (con su fecha original) y **después se quitan de la cola** con `repo_pendientes.modificar()`.
5. Las que la IA marca como `no_emocion` se quedan en la cola esperando a una persona.

## Qué pasa cuando el administrador revisa una palabra

1. El administrador escribe la contraseña en `views/admin.py`. Streamlit la comprueba llamando a `GET /admin/revision`: si responde 200, la guarda en `st.session_state` y `app.py` muestra la página de revisión en el menú.
2. `views/revision.py` pide la lista y la muestra con cuatro botones por palabra. Todas las llamadas pasan por `utils/api_admin.py`, que añade la contraseña en la cabecera `X-Admin-Password`.
3. En el backend, `comprobar_admin()` valida la contraseña **antes** de que se ejecute cualquier ruta `/admin`.
4. Según el botón:
   - **Positivo / Neutro / Negativo** → `clasificar_manual()` copia los registros al historial con su fecha original y después los quita de la cola.
   - **Eliminar** → `eliminar()` los borra de la cola, previa confirmación.

## Qué pasa cuando alguien abre la nube

`views/nube.py` traduce el selector a un valor de `dia` y hace siempre la misma petición:

| Opción | `dia` | Petición |
|---|---|---|
| General | `None` | `GET /conteo` |
| Hoy | la fecha de hoy | `GET /conteo?dia=AAAA-MM-DD` |
| Otro día | la elegida en el calendario | `GET /conteo?dia=AAAA-MM-DD` |

`GET /conteo` agrupa los registros del historial y `generar_nube()` dibuja el resultado. Las palabras de la cola todavía no aparecen.

## Responsabilidades por capa

| Capa | Fichero | Responsabilidad | No debe hacer |
|---|---|---|---|
| API | `main.py` | Definir rutas, orquestar y decidir en qué fichero se guarda | Leer o escribir ficheros directamente |
| Modelos | `schemas/palabra_schema.py` | Definir la forma de los datos que entran y salen | Contener lógica |
| Repositorio | `palabras_repository.py` | Leer, añadir y reescribir un fichero JSONL (con candado) | Decidir sentimientos o contar |
| Lógica | `normalizador.py` | Limpiar texto para poder comparar | Conocer emociones ni ficheros |
| Lógica | `analizador.py` | Clasificar con el diccionario | Llamar a la IA ni conocer HTTP |
| Lógica | `clasificador_ia.py` | Hablar con Gemini y normalizar su respuesta | Conocer los ficheros |
| Lógica | `gestor_pendientes.py` | Procesar la cola y mover registros al historial | Conocer HTTP |
| Lógica | `revision.py` | Listar, clasificar y eliminar las palabras `no_emocion` | Conocer HTTP ni contraseñas |
| Seguridad | `autenticacion.py` | Comprobar la contraseña de administrador | Conocer las palabras ni los ficheros |
| Lógica | `conteo_palabras.py` | Agrupar y contar registros | Acceder al fichero (pide los datos al repositorio) |
| Frontend | `envio_palabras.py` | Enviar palabras a la API, guardar las que fallan y reenviarlas | Pintar la interfaz ni clasificar |

## Decisiones de diseño

### El frontend solo habla con la API

Streamlit nunca abre los ficheros `.jsonl` del backend. El único fichero que maneja es el suyo, `sin_enviar.jsonl`, que es una sala de espera y no una fuente de datos: la nube nunca lo lee. Así, si algún día los del backend se sustituyen por una base de datos, solo cambia el repositorio; la interfaz ni se entera.

### Capa de repositorio

Todo el acceso a ficheros vive en una clase. La misma clase sirve para el historial y para la cola: en `main.py` se crean dos instancias, una por fichero. Si mañana cambia el formato de almacenamiento, hay un único sitio que modificar, y `conteo_palabras.py` se puede probar con datos de ejemplo sin tocar disco.

### Modelos en `schemas/`

Los modelos Pydantic (`Entrada`, `EntradaConFecha`, `EntradaGuardada`, `ConteoPalabra`...) viven en su propia carpeta. Los usan tanto `main.py` como `utils/`, y así ninguno tiene que importar del otro.

### JSON Lines en lugar de un array JSON

Con un array JSON habría que leer el fichero entero, añadir el elemento y reescribirlo en cada envío. Con JSON Lines basta con abrir el fichero en modo `"a"` (añadir) y escribir una línea. Es más rápido y más seguro cuando dos alumnos envían a la vez.

Reescribir el fichero solo hace falta en la cola, cuando se sacan registros ya analizados. Para eso existe `modificar()`.

### Separar el registro del análisis

Antes, `POST /palabras` llamaba a la IA en el momento. Se separó en dos pasos porque:

- **El alumno no espera:** la respuesta es instantánea aunque Gemini tarde o esté caído.
- **Se respeta la cuota:** Gemini permite 15 peticiones por minuto y 500 al día. Procesar la cola por rondas de 15 evita pasarse aunque toda la clase envíe a la vez.
- **Ninguna palabra se pierde:** si la IA falla, la palabra sigue en la cola y se reintenta en la siguiente ronda.

### Temporizador con `lifespan`

FastAPI ejecuta la función `lifespan` de `main.py` al arrancar y al apagarse. Al arrancar lanza `bucle_pendientes()` como tarea de fondo con `asyncio.create_task`, y al apagarse la cancela.

```text
uvicorn arranca ──► lifespan: create_task(bucle_pendientes)
                          │
                        yield  → la API atiende peticiones con normalidad
                          │
Ctrl+C          ──► lifespan: tarea.cancel()
```

El bucle tiene tres detalles importantes:

- **`asyncio.sleep(60)` y no `time.sleep(60)`:** `time.sleep` congelaría la API entera durante un minuto. `asyncio.sleep` deja que la API siga atendiendo peticiones mientras espera.
- **`asyncio.to_thread(procesar_pendientes, ...)`:** `procesar_pendientes` es código normal (no `async`) y espera la respuesta de Gemini. Ejecutarlo en otro hilo evita bloquear la API durante esa espera.
- **`try/except` dentro del `while`:** sin él, un solo error inesperado mataría el bucle para siempre y la cola dejaría de procesarse sin que nadie se enterase.

Solo se imprime en la terminal cuando la ronda analiza algo: el bucle se ejecuta 1.440 veces al día y, si imprimiera siempre, los mensajes útiles se perderían. Revisar la cola cuando está vacía no gasta cuota de Gemini, porque `procesar_pendientes()` sale antes de llamar a la IA.

Con una ronda de 15 palabras como máximo cada minuto, el temporizador respeta solo el límite de 15 peticiones por minuto de Gemini.

### Una llamada por palabra distinta

Si `futbol` aparece tres veces en la cola, se pregunta a la IA una sola vez y el resultado se aplica a los tres registros. Ahorra cuota y garantiza que la misma palabra no reciba sentimientos distintos en la misma ronda.

### Primero guardar en el historial, después quitar de la cola

Si el programa se cae entre los dos pasos, lo peor que puede pasar es que una palabra quede **duplicada** (en el historial y aún en la cola), nunca **perdida**. Un duplicado se detecta y se arregla; una respuesta perdida no se recupera.

### Candado y relectura en `modificar()`

`modificar()` hace todo (leer, transformar y reescribir) dentro de un `threading.Lock`, y `guardar()` usa el mismo candado. Además, `procesar_pendientes()` no escribe la lista que leyó al principio: dentro de `modificar()` vuelve a leer el fichero. Así, si un alumno envía una palabra mientras se espera a Gemini, esa palabra no se borra al reescribir la cola.

### `no_emocion` espera a una persona

Si la IA dice que una palabra no es una emoción (`teclado`, `asdasdasd`), no se descarta ni se adivina un sentimiento: queda en la cola marcada como `no_emocion`. Puede ser una broma, una errata o una emoción que la IA no ha entendido, y eso lo tiene que decidir una persona.

### La contraseña la comprueba el backend

Ocultar la página de revisión en Streamlit no protege nada: cualquiera puede llamar a la API directamente. Por eso la comprobación está en FastAPI, como dependencia del router `admin`. Toda ruta que se añada a ese router queda protegida automáticamente.

- **Cabecera y no URL:** las URL se guardan en el historial del navegador y en los registros del servidor.
- **Cerrado por defecto:** si falta `ADMIN_PASSWORD`, las rutas responden 503 en lugar de quedar abiertas.
- **`secrets.compare_digest` y no `==`:** evita que se pueda deducir la contraseña midiendo cuánto tarda la comparación.
- **Una sola contraseña, sin usuarios:** es suficiente para un único administrador y no necesita base de datos.

### La revisión actúa por palabra, no por registro

Si `asdasdasd` está cuatro veces en la cola, se muestra una sola fila y la acción se aplica a los cuatro registros. Así no hacen falta identificadores. La lista no muestra fechas, porque la hora podría delatar quién escribió la palabra.

La revisión solo toca registros `no_emocion`; los `pendiente` son del temporizador. Así no se pisan.

### Sin botón de "reintentar con la IA"

Los fallos de la IA dejan la palabra en `pendiente` y el temporizador ya los reintenta. Una `no_emocion` sí tuvo respuesta, y preguntar otra vez con el mismo modelo y el mismo prompt gastaría cuota para obtener, casi siempre, lo mismo.

### El servidor pone el sentimiento; la fecha, salvo en los reenvíos

En un envío normal el cliente solo manda la palabra y el servidor pone la fecha. En un reenvío, el frontend manda también la fecha original: si la API cae el lunes y vuelve el martes, las palabras del lunes deben contar el lunes, o el selector de días de la nube mostraría datos falsos. Si llega una fecha futura, el servidor la cambia por la actual.

El sentimiento lo calcula siempre el servidor: nadie puede elegir el que quiere que se muestre. La fecha también se conserva al pasar de la cola al historial, para que la palabra cuente en el día en que se escribió y no en el día en que se analizó.

### El formulario se muestra aunque la API esté caída

Antes, el cuestionario consultaba `GET /salud` y ocultaba el formulario si la API no respondía. Ahora se muestra siempre: es justo en ese momento cuando hace falta poder guardar la respuesta.

### El reenvío ocurre con las visitas

Streamlit solo ejecuta el código de una página cuando alguien la abre o interactúa con ella. Por eso el reenvío se lanza desde el Cuestionario y no con un temporizador: no necesita procesos en segundo plano, a cambio de que las palabras esperen hasta la siguiente visita.

Streamlit atiende a cada alumno en un hilo distinto, así que `envio_palabras.py` usa un `threading.Lock`, igual que el repositorio del backend.

### Normalizar antes de comparar

`normalizar()` pasa a minúsculas, quita espacios y elimina tildes (respetando la `ñ`), y las claves del diccionario pasan por la misma función. Sin esto, `"Tranquilo"` y `"tranquilo "` serían palabras distintas. La respuesta de Gemini también pasa por `normalizar()`, porque puede llegar con mayúsculas o espacios.

### La clave de la IA vive en el backend

La llamada a Gemini se hace desde FastAPI y la clave se lee de `.env`, que no se sube a Git. El frontend nunca ve la clave: si estuviera en Streamlit, cualquiera podría encontrarla.

### La nube agrupa por palabra

`WordCloud` necesita **una** frecuencia y **un** color por palabra. Si la misma palabra aparece con dos sentimientos distintos, `generar_nube()` suma las cantidades y pinta la palabra con el sentimiento más repetido.

## Limitaciones conocidas

- **Errores de la IA sin clasificar:** cualquier error de Gemini detiene la ronda igual y se reintenta al minuto siguiente. Si el problema es de configuración (clave o modelo incorrectos), el temporizador lo reintentará cada minuto sin éxito, y el aviso solo aparece en la terminal. Está previsto distinguir entre esperar (cuota o servicio caído), parar (clave o modelo incorrectos) y mandar a revisión (respuesta rara de una palabra concreta).
- **Respuesta de la IA sin validar:** si Gemini responde algo distinto de `positivo`, `neutro`, `negativo` o `no_emocion` (por ejemplo, `"Positivo."`), la palabra se queda como `pendiente` y se vuelve a preguntar en cada ronda, gastando cuota.
- **Palabras sin normalizar al guardar:** `POST /palabras` guarda la palabra tal como llega. Los botones envían `Agobiado` y si alguien escribe `agobiado`, la nube las cuenta como dos palabras distintas.
- **Las clasificaciones manuales no se recuerdan:** si alguien vuelve a enviar una palabra ya revisada a mano, entra otra vez en la cola y se pregunta a la IA.
- **Sin límite de intentos de contraseña:** la API no bloquea a quien prueba muchas contraseñas seguidas. Antes del despliegue hay que usar una contraseña larga y HTTPS.
- **`GET /conteo` devuelve una hora exacta y es pública:** incluye la fecha del último registro de cada palabra. Si solo se ha enviado una vez, revela cuándo se escribió.
- **Clave obligatoria al arrancar:** el cliente de Gemini se crea al importar `clasificador_ia.py`, así que sin `GEMINI_API_KEY` el backend no arranca, aunque nadie llame a la IA.
- **Persistencia en producción:** un fichero local no sobrevive en plataformas *serverless* (como Vercel) y puede perderse en planes gratuitos que reinician el servicio. Antes del despliegue público hay que elegir un alojamiento con disco persistente o cambiar a una base de datos.
- **Candado por proceso:** el `threading.Lock` protege los ficheros dentro de un mismo servidor. Si algún día se arrancan varios procesos de Uvicorn (`--workers`), cada uno tendría su candado y podrían pisarse.
- **Reenvío ligado a las visitas:** las palabras sin enviar no salen en cuanto vuelve la API, sino la siguiente vez que alguien abre o usa el Cuestionario.
- **Posibles duplicados al reenviar:** si la API guarda la palabra pero tarda más de 5 segundos en responder, el frontend la da por no enviada y la manda otra vez.
- **Fecha falsificable:** `POST /palabras` es pública y acepta una fecha pasada, así que quien llame a la API directamente puede registrar palabras en días anteriores.
- **`sin_enviar.jsonl` depende del disco del frontend:** en plataformas con disco temporal (como Streamlit Community Cloud), un reinicio antes del reenvío borra esas palabras.