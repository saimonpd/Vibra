# Vibra

**Vibra es un termómetro emocional para el aula.** Cada alumno resume en una palabra cómo se siente, la aplicación clasifica esa palabra como positiva, neutra o negativa, y la clase entera se ve reflejada en una nube de palabras coloreada.

Está pensada para que un grupo detecte a tiempo cuándo conviene parar y hablar de cómo está, sin que nadie tenga que exponerse: las respuestas son anónimas.

```text
Alumno escribe "motivado" ──► Vibra la clasifica (positivo) ──► aparece en la nube de la clase
Alumno escribe "nervioso" ──► cola de pendientes ──► la IA (Gemini) la clasifica ──► aparece en la nube
```

## Índice

- [Funcionalidades](#funcionalidades)
- [Tecnologías](#tecnologías)
- [Requisitos](#requisitos)
- [Instalación y ejecución](#instalación-y-ejecución)
- [Problemas frecuentes](#problemas-frecuentes)
- [Uso](#uso)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Documentación adicional](#documentación-adicional)
- [Privacidad](#privacidad)
- [Hoja de ruta](#hoja-de-ruta)
- [Autoría](#autoría)

## Funcionalidades

- **Cuestionario anónimo:** elige una de las 10 emociones predefinidas o escribe tu propia palabra.
- **Registro y análisis separados:** las emociones conocidas se clasifican al instante con un diccionario; las desconocidas se guardan en una cola de `pendiente` y el alumno no tiene que esperar a la IA.
- **Clasificación automática con IA:** un temporizador del backend revisa la cola cada minuto y Gemini analiza las palabras pendientes (como máximo 15 por ronda, una sola llamada por palabra aunque se repita). Lo que no es una emoción queda como `no_emocion` para que lo revise una persona.
- **Panel de administrador:** con contraseña, permite revisar las palabras `no_emocion` y asignarles un sentimiento a mano o eliminarlas.
- **Nube de palabras:** cuanto más se repite una palabra, más grande se dibuja. El color indica el sentimiento: verde (positivo), gris (neutro) y rojo (negativo).
- **Nube por días:** un selector permite ver todas las respuestas (General), las de hoy o las de otro día.
- **API documentada:** FastAPI genera una documentación interactiva en `/docs`.
- **Ninguna respuesta se pierde si cae el backend:** el frontend guarda la palabra con su fecha en un fichero local y la reenvía cuando el servicio vuelve.
- **Aviso si el servicio falla:** el alumno ve un mensaje claro en lugar de un error técnico.

## Tecnologías

| Capa | Tecnología | Para qué se usa |
|---|---|---|
| Backend | [FastAPI](https://fastapi.tiangolo.com/) + Uvicorn | API REST y servidor |
| Backend | [Pydantic](https://docs.pydantic.dev/) | Validación de los datos de entrada y salida (`schemas/`) |
| Backend | [google-genai](https://ai.google.dev/) (modelo `gemini-3.1-flash-lite`) | Clasificar las palabras que no están en el diccionario |
| Frontend | [Streamlit](https://streamlit.io/) | Interfaz web (navegación con `st.navigation`) |
| Frontend | [wordcloud](https://github.com/amueller/word_cloud) + matplotlib + numpy | Generación de la nube |
| Ambos | requests + python-dotenv | Llamadas a la API y lectura de `.env` |
| Datos | Ficheros JSON Lines | Persistencia sencilla, sin base de datos |

## Requisitos

- **Python entre 3.10 y 3.13** (recomendado 3.13). Evita versiones recién salidas: algunas librerías (como `pyarrow`, que usa Streamlit) tardan en publicar paquetes precompilados y la instalación falla.
- Git
- Windows (PowerShell) o macOS (Terminal, zsh)
- Una versión reciente de Streamlit (el código usa `st.navigation` y `st.pills`)
- Una **clave de la API de Gemini** (se consigue gratis en Google AI Studio). Es obligatoria: el backend crea el cliente de Gemini al arrancar y sin clave no se inicia.

## Instalación y ejecución

Necesitas **dos terminales**, una para el backend y otra para el frontend. Los comandos cambian según el sistema operativo; el código es el mismo.

| Acción | Windows (PowerShell) | macOS (Terminal) |
|---|---|---|
| Crear el entorno virtual | `python -m venv venv` | `python3.13 -m venv venv` |
| Activarlo | `.\venv\Scripts\Activate.ps1` | `source venv/bin/activate` |
| Copiar la plantilla de configuración | `copy example.env .env` | `cp example.env .env` |

> Una vez activado el entorno (verás `(venv)` al inicio de la línea), `python` apunta siempre al Python del entorno en ambos sistemas.

### 1. Configuración (`.env`)

En la **raíz del proyecto** (la carpeta `Vibra/`), copia la plantilla:

```bash
cp example.env .env        # macOS
copy example.env .env      # Windows
```

Abre `.env` y rellena los valores:

```text
GEMINI_API_KEY=tu_clave_de_gemini
API_URL=http://127.0.0.1:8000
ADMIN_PASSWORD=cual_tu_quieras
```

| Variable | La usa | Para qué |
|---|---|---|
| `GEMINI_API_KEY` | backend | Autenticarse en la API de Gemini |
| `API_URL` | frontend | Dirección del backend |
| `ADMIN_PASSWORD` | backend | Contraseña del panel de administrador. Usa letras sin tildes, números y guiones. Si falta, el panel queda cerrado |

Si cambias algún valor, reinicia los servidores: el `.env` solo se lee al arrancar.

Un único `.env` en la raíz sirve para los dos: `load_dotenv()` busca el fichero subiendo de carpeta en carpeta desde el código que lo llama.

> ⚠️ El archivo `.env` **nunca se sube a Git** (está en `.gitignore`). Lo que se comparte es `example.env`, que solo lista los nombres de las variables, sin valores reales. Por eso hay que crearlo en cada ordenador nuevo.

### 2. Backend

**Windows**

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

**macOS**

```bash
cd backend
python3.13 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

La API queda disponible en http://127.0.0.1:8000 y su documentación interactiva en http://127.0.0.1:8000/docs.

### 3. Frontend

**Windows**

```powershell
cd frontend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

**macOS**

```bash
cd frontend
python3.13 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Se abre en http://localhost:8501.

## Problemas frecuentes

| Problema | Sistema | Solución |
|---|---|---|
| PowerShell bloquea `Activate.ps1` | Windows | `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process` (solo afecta a esa terminal) |
| `pip.exe` bloqueado por Windows Defender | Windows | Usar siempre `python -m pip ...` |
| `Failed building wheel for pyarrow` / `Could not find a package configuration file provided by "Arrow"` | Todos | El entorno usa un Python demasiado nuevo (p. ej. 3.15) y `pyarrow` no tiene paquete precompilado. Borra el entorno (`deactivate` y luego `rm -rf venv`), créalo con Python 3.13 (`python3.13 -m venv venv`) y vuelve a instalar |
| `zsh: command not found: python` | macOS | Fuera del entorno virtual usa `python3`. Dentro del entorno (con `(venv)` visible) `python` ya funciona |
| `python3.13: command not found` | macOS | Instálalo con `brew install python@3.13` o desde python.org |
| `No module named '...'` | Todos | Faltan dependencias: activa el entorno y ejecuta `python -m pip install -r requirements.txt` |
| `externally-managed-environment` al instalar | macOS | Estás instalando fuera del entorno virtual. Actívalo con `source venv/bin/activate` y comprueba que ves `(venv)` |
| Error compilando `wordcloud` u otra librería | macOS | Instala las herramientas de compilación: `xcode-select --install` y reintenta |
| No veo el archivo `.env` en Finder | macOS | Los archivos que empiezan por punto están ocultos. Pulsa `Cmd + Shift + .` o ábrelo con `nano .env` |
| El cuestionario dice que ha guardado la respuesta y que se enviará cuando vuelva el servicio | Todos | El frontend no puede hablar con la API; la palabra está a salvo en `frontend/datos/sin_enviar.jsonl`. Comprueba que el backend está arrancado, que `API_URL` en `.env` es correcta y que `http://127.0.0.1:8000/salud` responde |
| El backend ha vuelto, pero `sin_enviar.jsonl` sigue ahí | Todos | El reenvío se hace al abrir o usar la página **Cuestionario**: ábrela o recárgala. Si continúa, mira los mensajes `[envio]` en la terminal del frontend |
| `cannot import name 'load_dotenv'` | Todos | Está instalado el paquete equivocado. Desinstala `dotenv` e instala `python-dotenv` |
| El backend no arranca y el error menciona la clave o `api_key` de Gemini | Todos | Falta `GEMINI_API_KEY` en `.env`, o el `.env` no está en la raíz del proyecto |
| Una palabra enviada no aparece en la nube | Todos | Es una palabra desconocida y está en la cola: el temporizador la analiza en menos de un minuto (o fuérzalo con `POST /admin/pendientes/procesar`, ver [Uso](#uso)). Si quedó como `no_emocion`, revísala en el [panel de administrador](#revisar-palabras-panel-de-administrador) |
| Las palabras se quedan en `pendiente` y nunca se analizan | Todos | Mira la terminal del backend: los mensajes `[pendientes]` o `[timer]` muestran el error de Gemini (clave incorrecta, cuota agotada, sin conexión...) |
| Una ruta `/admin/...` responde 401 | Todos | La contraseña falta o no es correcta. Si abres la ruta en la barra del navegador siempre da 401, porque ahí no se puede enviar la cabecera: usa `/docs` o el panel |
| Una ruta `/admin/...` responde 503, o el panel dice que el acceso no está disponible | Todos | Falta `ADMIN_PASSWORD` en `.env`. Añádela y reinicia el backend |

## Uso

### Enviar una palabra

1. Entra en **Cuestionario**.
2. Elige una emoción de la lista **o** escribe otra palabra en el campo "Otra". Si escribes algo ahí, tiene prioridad sobre lo seleccionado.
3. Pulsa **Enviar**.

Si la palabra es una de las 10 conocidas, aparece en la nube al momento. Si no, entra en la cola de pendientes y aparece cuando la IA la analiza (normalmente en menos de un minuto).

Si el backend está caído, la palabra se guarda en el frontend y se envía, con su fecha original, la próxima vez que alguien abra o use el Cuestionario con el servicio ya disponible.

### Ver la nube de la clase

1. Entra en **Nube**.
2. Elige qué quieres ver:
   - **General:** todas las respuestas.
   - **Hoy:** solo las de hoy.
   - **Otro día:** aparece un calendario para elegir la fecha.
3. Consulta el resultado. Si hay menos de 5 respuestas, la página lo avisa: la nube mejora cuando hay más.

### Revisar palabras (panel de administrador)

1. Entra en **Admin** y escribe la contraseña (`ADMIN_PASSWORD`).
2. Abre **Revision** en el menú lateral. Verás las palabras que la IA marcó como `no_emocion`, agrupadas y con el número de veces que se enviaron.
3. Elige qué hacer con cada una. La acción se aplica a todas sus repeticiones:
   - **Positivo / Neutro / Negativo:** pasa al historial con ese sentimiento y su fecha original, y aparece en la nube.
   - **Eliminar:** se borra de la cola, previa confirmación. No se puede deshacer.
4. Pulsa **Cerrar sesión** al terminar. La sesión también se pierde al recargar la página.

### Analizar las palabras pendientes con la IA

No hace falta hacer nada: al arrancar el backend se activa un temporizador (en la terminal verás `[timer] Procesamiento de pendientes activado`) que cada 60 segundos procesa la cola. Cuando analiza algo, lo muestra en la terminal:

```text
[timer] {'analizadas': 3, 'movidas': 2, 'revision_manual': 1}
```

Si quieres forzar una ronda sin esperar al minuto (por ejemplo, para hacer pruebas), llama a esta ruta con la contraseña de administrador en la cabecera `X-Admin-Password`. Cada llamada procesa como máximo 15 palabras distintas.

**Windows (PowerShell)**

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/admin/pendientes/procesar `
  -Headers @{ "X-Admin-Password" = "tu_contraseña" }
```

**macOS (Terminal)**

```bash
curl -X POST http://127.0.0.1:8000/admin/pendientes/procesar \
  -H "X-Admin-Password: tu_contraseña"
```

Respuesta:

```json
{ "analizadas": 3, "movidas": 2, "revision_manual": 1 }
```

### Probar la API directamente

**Windows (PowerShell)**

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/palabras `
  -ContentType "application/json" `
  -Body '{"palabra": "motivado"}'
```

**macOS (Terminal)**

```bash
curl -X POST http://127.0.0.1:8000/palabras \
  -H "Content-Type: application/json" \
  -d '{"palabra": "motivado"}'
```

Respuesta:

```json
{ "palabra": "motivado", "sentimiento": "positivo", "fecha": "2026-11-23T09:26:19" }
```

También puedes probar todas las rutas desde <http://127.0.0.1:8000/docs>. Para las de administrador, pulsa antes **Authorize** y escribe la contraseña.

## Estructura del proyecto

```text
Vibra/
├── backend/
│   ├── main.py                          # Rutas de la API y temporizador de la cola (lifespan)
│   ├── schemas/
│   │   └── palabra_schema.py            # Modelos Pydantic de entrada y salida
│   ├── database/
│   │   ├── palabras.jsonl               # Historial: palabras ya clasificadas (se genera solo)
│   │   ├── pendientes.jsonl             # Cola: palabras que esperan a la IA o a una persona
│   │   └── repository/palabras_repository.py   # Único acceso a los ficheros (con candado)
│   └── utils/
│       ├── normalizador.py              # Minúsculas, sin espacios ni tildes (respeta la ñ)
│       ├── analizador.py                # Clasifica con el diccionario de 10 emociones
│       ├── clasificador_ia.py           # Llamada a Gemini
│       ├── gestor_pendientes.py         # Procesa la cola de pendientes con la IA
│       ├── revision.py                  # Revisión manual: listar, clasificar y eliminar
│       ├── autenticacion.py             # Comprueba la contraseña de administrador
│       └── conteo_palabras.py           # Cuenta palabras por sentimiento
├── frontend/
│   ├── app.py                           # Navegación entre páginas
│   ├── views/                           # inicio.py, registro.py, nube.py, admin.py (acceso), revision.py
│   ├── utils/
│   │   ├── envio_palabras.py            # Envía palabras a la API; si falla, las guarda y las reenvía
│   │   ├── grafico_nube.py              # Dibuja la nube
│   │   ├── lista_emociones.py           # Las 10 emociones del cuestionario
│   │   └── api_admin.py                 # Llamadas a las rutas /admin
│   └── datos/
│       └── sin_enviar.jsonl             # Palabras sin enviar (solo existe si la API ha fallado; no se sube a Git)
├── arquitectura.md                      # Cómo encajan las piezas y por qué
├── referencia-api.md                    # Rutas, parámetros y respuestas
├── example.env                          # Plantilla de variables de entorno
└── README.md
```

Cada módulo (`backend/` y `frontend/`) tiene su propio entorno virtual `venv/` para aislar las dependencias.

## Documentación adicional

- [Referencia de la API](referencia-api.md): rutas, parámetros, respuestas y errores.
- [Arquitectura y decisiones de diseño](arquitectura.md): cómo se conectan las piezas y por qué se hicieron así.
- [Tests](tests.md): qué comprueban, cómo ejecutarlos y cómo añadir uno nuevo.

## Privacidad

Las palabras son anónimas: la aplicación **no guarda quién las escribe**. Solo se almacenan la palabra, su sentimiento y la fecha.

Si el backend no está disponible, la palabra y su fecha se guardan de forma temporal en el servidor del frontend (`frontend/datos/`, excluido de Git) y se borran de ahí al enviarse.

El historial completo solo se puede consultar con la contraseña de administrador, y el panel de revisión no muestra fechas.

Para clasificar las palabras desconocidas se envía **solo la palabra** a la API de Gemini (Google), sin fecha ni ningún dato del alumno.

## Hoja de ruta

- [x] Estructura modular backend / frontend
- [x] Comunicación Streamlit ↔ FastAPI
- [x] Cuestionario con emociones predefinidas y palabra libre
- [x] Persistencia en JSON Lines con capa de repositorio
- [x] Clasificación con diccionario de emociones conocidas
- [x] Nube de palabras coloreada por sentimiento
- [x] Separar registro y análisis: cola de pendientes
- [x] Clasificar con IA (Gemini) las palabras pendientes, máximo 15 por ronda
- [x] Temporizador que procese la cola automáticamente cada minuto
- [x] Panel de administrador para revisar las palabras `no_emocion`: asignar el sentimiento a mano o eliminarlas
- [x] Selector General / Hoy / Otro día en la página Nube
- [x] Guardar la respuesta en local si la API no está disponible y reenviarla después
- [x] Tests
- [ ] Despliegue público

## Autoría

Saimon: proyecto de aprendizaje guiado por mi profesora.