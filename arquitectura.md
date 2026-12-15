# Arquitectura y decisiones de diseño

Documento de **explicación**: cuenta cómo encajan las piezas y por qué se tomaron ciertas decisiones. Para consultar rutas y formatos, ve a la [Referencia de la API](referencia-api.md).

## Visión general

```text
Navegador ──► Streamlit (frontend, :8501) ──HTTP/JSON──► FastAPI (backend, :8000)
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

## Qué pasa cuando un alumno envía una palabra

1. El alumno elige una emoción o escribe una palabra en `views/registro.py`.
2. El frontend hace `POST /palabras` con `{"palabra": "..."}`.
3. FastAPI valida el cuerpo con el modelo `Entrada` de `schemas/` (1 a 30 caracteres).
4. `main.py` llama a `clasificar()`, que normaliza la palabra y la busca en el diccionario de 10 emociones.
5. `main.py` decide dónde se guarda:
   - Si es conocida → `repo.guardar()` añade una línea a `palabras.jsonl` (historial).
   - Si no → `repo_pendientes.guardar()` la añade a `pendientes.jsonl` (cola) con sentimiento `pendiente`.
6. La API responde al momento con el registro guardado. El alumno **nunca espera a la IA**.

## Qué pasa con las palabras pendientes

1. Alguien llama a `POST /pendientes/procesar` (de momento a mano; el objetivo es un temporizador cada minuto).
2. `procesar_pendientes()` lee la cola y se queda con los registros `pendiente`.
3. Saca hasta 15 palabras distintas y pregunta a Gemini por cada una con `clasificador_IA()`.
4. Las clasificadas se **guardan primero en el historial** (con su fecha original) y **después se quitan de la cola** con `repo_pendientes.modificar()`.
5. Las que la IA marca como `no_emocion` se quedan en la cola esperando a una persona.

Cuando alguien abre la página **Nube**, el recorrido es el inverso: `GET /conteo` agrupa los registros del historial y `generar_nube()` dibuja el resultado. Las palabras de la cola todavía no aparecen.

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
| Lógica | `conteo_palabras.py` | Agrupar y contar registros | Acceder al fichero (pide los datos al repositorio) |

## Decisiones de diseño

### El frontend solo habla con la API

Streamlit nunca abre los ficheros `.jsonl`. Así, si algún día se sustituyen por una base de datos, solo cambia el repositorio; la interfaz ni se entera.

### Capa de repositorio

Todo el acceso a ficheros vive en una clase. La misma clase sirve para el historial y para la cola: en `main.py` se crean dos instancias, una por fichero. Si mañana cambia el formato de almacenamiento, hay un único sitio que modificar, y `conteo_palabras.py` se puede probar con datos de ejemplo sin tocar disco.

### Modelos en `schemas/`

Los modelos Pydantic (`Entrada`, `EntradaGuardada`, `ConteoPalabra`) viven en su propia carpeta. Los usan tanto `main.py` como `utils/`, y así ninguno tiene que importar del otro.

### JSON Lines en lugar de un array JSON

Con un array JSON habría que leer el fichero entero, añadir el elemento y reescribirlo en cada envío. Con JSON Lines basta con abrir el fichero en modo `"a"` (añadir) y escribir una línea. Es más rápido y más seguro cuando dos alumnos envían a la vez.

Reescribir el fichero solo hace falta en la cola, cuando se sacan registros ya analizados. Para eso existe `modificar()`.

### Separar el registro del análisis

Antes, `POST /palabras` llamaba a la IA en el momento. Se separó en dos pasos porque:

- **El alumno no espera:** la respuesta es instantánea aunque Gemini tarde o esté caído.
- **Se respeta la cuota:** Gemini permite 15 peticiones por minuto y 500 al día. Procesar la cola por rondas de 15 evita pasarse aunque toda la clase envíe a la vez.
- **Ninguna palabra se pierde:** si la IA falla, la palabra sigue en la cola y se reintenta en la siguiente ronda.

### Una llamada por palabra distinta

Si `futbol` aparece tres veces en la cola, se pregunta a la IA una sola vez y el resultado se aplica a los tres registros. Ahorra cuota y garantiza que la misma palabra no reciba sentimientos distintos en la misma ronda.

### Primero guardar en el historial, después quitar de la cola

Si el programa se cae entre los dos pasos, lo peor que puede pasar es que una palabra quede **duplicada** (en el historial y aún en la cola), nunca **perdida**. Un duplicado se detecta y se arregla; una respuesta perdida no se recupera.

### Candado y relectura en `modificar()`

`modificar()` hace todo (leer, transformar y reescribir) dentro de un `threading.Lock`, y `guardar()` usa el mismo candado. Además, `procesar_pendientes()` no escribe la lista que leyó al principio: dentro de `modificar()` vuelve a leer el fichero. Así, si un alumno envía una palabra mientras se espera a Gemini, esa palabra no se borra al reescribir la cola.

### `no_emocion` espera a una persona

Si la IA dice que una palabra no es una emoción (`teclado`, `asdasdasd`), no se descarta ni se adivina un sentimiento: queda en la cola marcada como `no_emocion`. Puede ser una broma, una errata o una emoción que la IA no ha entendido, y eso lo tiene que decidir una persona.

### El servidor pone el sentimiento y la fecha

El cliente solo envía la palabra. Así nadie puede falsear la hora ni elegir el sentimiento que quiere que se muestre. La fecha se conserva al pasar de la cola al historial, para que la palabra cuente en el día en que se escribió y no en el día en que se analizó.

### Normalizar antes de comparar

`normalizar()` pasa a minúsculas, quita espacios y elimina tildes (respetando la `ñ`), y las claves del diccionario pasan por la misma función. Sin esto, `"Tranquilo"` y `"tranquilo "` serían palabras distintas. La respuesta de Gemini también pasa por `normalizar()`, porque puede llegar con mayúsculas o espacios.

### La clave de la IA vive en el backend

La llamada a Gemini se hace desde FastAPI y la clave se lee de `.env`, que no se sube a Git. El frontend nunca ve la clave: si estuviera en Streamlit, cualquiera podría encontrarla.

### La nube agrupa por palabra

`WordCloud` necesita **una** frecuencia y **un** color por palabra. Si la misma palabra aparece con dos sentimientos distintos, `generar_nube()` suma las cantidades y pinta la palabra con el sentimiento más repetido.

## Limitaciones conocidas

- **Análisis manual:** la cola solo se procesa cuando alguien llama a `POST /pendientes/procesar`. Falta el temporizador automático.
- **Errores de la IA sin clasificar:** cualquier error de Gemini detiene la ronda igual. Está previsto distinguir entre esperar (cuota), avisar (fallo del servicio) y parar todo (clave o modelo incorrectos).
- **Revisión de `no_emocion`:** de momento solo se puede hacer editando `pendientes.jsonl` a mano. Está previsto un panel de administrador.
- **Clave obligatoria al arrancar:** el cliente de Gemini se crea al importar `clasificador_ia.py`, así que sin `GEMINI_API_KEY` el backend no arranca, aunque nadie llame a la IA.
- **Persistencia en producción:** un fichero local no sobrevive en plataformas *serverless* (como Vercel) y puede perderse en planes gratuitos que reinician el servicio. Antes del despliegue público hay que elegir un alojamiento con disco persistente o cambiar a una base de datos.
- **Candado por proceso:** el `threading.Lock` protege los ficheros dentro de un mismo servidor. Si algún día se arrancan varios procesos de Uvicorn (`--workers`), cada uno tendría su candado y podrían pisarse.
- **Cuestionario sin conexión:** si la API no responde, la respuesta se pierde. Está en la hoja de ruta guardarla en local y reenviarla después.