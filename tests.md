# Tests

Documento de **explicación**: qué comprueban los tests de Vibra, cómo ejecutarlos y cómo añadir uno nuevo. Para entender cómo encajan las piezas que prueban, ve a [Arquitectura](arquitectura.md).

## Qué es un test

Un test es una función que ejecuta una parte del programa y comprueba que el resultado es el esperado. Si no lo es, falla y avisa.

Sirven sobre todo para **cambiar código sin miedo**: si al modificar algo se rompe otra parte, lo descubres en segundos y no cuando un alumno envía su palabra.

Casi todos siguen tres pasos:

```python
def test_guardar_una_palabra(repo):
    repo.guardar("triste", "negativo", "2026-12-15T10:00:00")  # 1 y 2. Preparar y actuar
    assert repo.contar_registros() == 1                        # 3. Comprobar
```

`assert` significa "esto tiene que ser verdad". Si no lo es, el test falla.

## Cómo ejecutarlos

Backend y frontend tienen sus propios tests, porque cada uno tiene su propio entorno virtual. Hazlo en `backend/` y repítelo en `frontend/`:

**macOS**

```bash
cd backend
source venv/bin/activate
python -m pip install -r requirements-dev.txt   # solo la primera vez
python -m pytest
```

**Windows**

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt   # solo la primera vez
python -m pytest
```

No hace falta arrancar los servidores. El resultado esperado es `45 passed` en el backend y `21 passed` en el frontend.

`requirements-dev.txt` instala lo mismo que `requirements.txt` más las herramientas de test, que no hacen falta para usar la aplicación.

| Comando | Para qué |
|---|---|
| `python -m pytest -v` | Ver el nombre de cada test |
| `python -m pytest tests/test_api.py` | Ejecutar un solo fichero |
| `python -m pytest -k conteo` | Ejecutar los que contienen "conteo" en el nombre |
| `python -m pytest -x` | Parar en el primer fallo |

## Por qué son seguros

Los tests **no tocan los datos reales, no llaman a Gemini y no necesitan conexión**. De eso se encarga `conftest.py`, un fichero que pytest carga solo antes de empezar:

| Lo real | En los tests |
|---|---|
| `palabras.jsonl` y `pendientes.jsonl` | Ficheros temporales, nuevos en cada test |
| `sin_enviar.jsonl` | Fichero temporal |
| Gemini | Respuestas inventadas. Si un test olvida simularla, falla en vez de gastar cuota |
| El backend (visto desde el frontend) | `ApiFalsa`: responde lo que le digamos o simula estar caída |
| Claves y contraseña del `.env` | Valores de prueba |
| `logs/vibra.log` | Carpeta temporal |

> El backend comprueba los `.jsonl` reales al cargarse, solo en lectura. Si uno está dañado, los tests tampoco arrancan, igual que el programa.

## Qué comprueba cada fichero

### Backend (45)

| Fichero | Tests | Qué comprueba |
|---|---|---|
| `test_clasificar.py` | 7 | Que `normalizar()` quita mayúsculas, espacios y tildes pero respeta la ñ, y que el diccionario clasifica bien o devuelve `pendiente` |
| `test_repositorio.py` | 4 | Guardar, leer y filtrar por día; que 100 envíos simultáneos no pierden ninguno; que el conteo agrupa y ordena |
| `test_pendientes.py` | 5 | La cola de la IA: ver abajo |
| `test_api.py` | 19 | Las rutas: ver abajo |
| `test_configuracion.py` | 10 | Que el programa se detiene si falta algo imprescindible: ver abajo |

**La cola de la IA** (`test_pendientes.py`)

- Una palabra analizada pasa al historial con su fecha original, y si está repetida solo se pregunta una vez.
- Una `no_emocion` se queda esperando a una persona y no se vuelve a preguntar.
- Si la IA falla, la palabra sigue pendiente y el error queda en el log, sin la palabra.
- Si la IA responde algo no válido, la palabra sigue pendiente y se avisa.
- Nunca se analizan más de 15 palabras por ronda.

**Las rutas** (`test_api.py`)

- Las palabras conocidas van al historial y las desconocidas a la cola.
- Los datos no válidos se rechazan con 422 y no se guarda nada.
- Un reenvío conserva su fecha, y una fecha futura se cambia por la actual.
- `/conteo` filtra por día.
- Las cinco rutas `/admin` responden 401 sin la contraseña correcta, y 503 si no está configurada.
- Clasificar y eliminar a mano solo afectan a las palabras `no_emocion`.
- Un error inesperado queda en el log, pero el cliente no ve los detalles.

**La configuración** (`test_configuracion.py`)

- Se detiene sin `GEMINI_API_KEY`, con la contraseña de `example.env` o con un `.jsonl` dañado (e indica la línea).
- Sin `ADMIN_PASSWORD` solo avisa.
- Un test arranca `main.py` en otro proceso y confirma que de verdad se cierra.

### Frontend (21)

| Fichero | Tests | Qué comprueba |
|---|---|---|
| `test_envio_palabras.py` | 8 | Qué resultado da cada respuesta de la API; que las palabras sin enviar se reenvían con su fecha, no se pierden si sigue caída y una rechazada no bloquea a las demás |
| `test_paginas.py` | 13 | Las páginas de verdad, sin navegador, con `AppTest` de Streamlit |

`test_paginas.py` rellena campos y pulsa botones como haría un alumno: enviar una palabra, enviar vacío, enviar con la API caída, elegir un día en la nube y entrar como administrador. También comprueba que la app no carga sin una `API_URL` válida y que un error inesperado muestra un mensaje amable y queda en el log.

## Piezas de pytest que se usan

| Pieza | Qué hace |
|---|---|
| `@pytest.fixture` | Prepara algo que varios tests necesitan. El test lo recibe poniendo su nombre como parámetro: `def test_x(repo)` |
| `autouse=True` | La fixture se aplica a todos los tests sin pedirla |
| `@pytest.mark.parametrize` | Repite el mismo test con datos distintos. Cada caso cuenta como un test |
| `monkeypatch` | Sustituye algo durante un test (una función, una variable) y lo restaura al terminar |
| `tmp_path` | Carpeta temporal y vacía para cada test |
| `caplog` | Permite leer lo que se ha escrito en los logs |
| `pytest.raises` | Comprueba que el código lanza un error concreto |

## Cómo leer un fallo

```text
    def test_guardar_una_palabra(repo):
        repo.guardar("triste", "negativo", "2026-12-15T10:00:00")
>       assert repo.contar_registros() == 2
E       assert 1 == 2
FAILED tests/test_repositorio.py::test_guardar_una_palabra
```

- `>` marca la línea que ha fallado.
- `E` muestra los valores reales: se obtuvo `1` y se esperaba `2`.
- La última línea dice el fichero y el test.

Después, decide cuál de los dos está mal: si el programa ya no hace lo que debe, arregla **el código**; si cambiaste el comportamiento a propósito, actualiza **el test**. No cambies un test solo para que se ponga en verde.

## Cómo añadir un test

1. Elige el fichero que corresponda, o crea uno en `tests/` que empiece por `test_`.
2. Escribe una función que empiece por `test_` y cuyo nombre diga qué debe pasar.
3. Pide las fixtures que necesites (`repo`, `api`, `admin`...).
4. Ejecuta el test y **comprueba que falla cuando debe**: rompe el código un momento. Un test que nunca falla no protege nada.

Al arreglar un fallo, escribe primero el test que lo reproduce y después el arreglo. Así no puede volver sin que te enteres.

## Qué no cubren

- **La IA real:** no se comprueba si Gemini clasifica bien, solo qué hace Vibra con sus respuestas.
- **El temporizador de 60 segundos:** se prueba la ronda (`procesar_pendientes()`), pero no el bucle que la repite.
- **Backend y frontend juntos:** cada uno se prueba por separado. Si cambia el formato de una ruta, hay que actualizar también `ApiFalsa`.
- **La página de revisión del administrador:** se prueban sus rutas en el backend, pero no sus botones.
- **El aspecto visual:** se comprueba que la nube se genera, no cómo se ve.
