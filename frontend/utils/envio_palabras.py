import json
import logging
import os
import threading
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("vibra.envio")
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
FICHERO = Path(__file__).parent.parent / "datos" / "sin_enviar.jsonl"

# Streamlit atiende a cada alumno en un hilo distinto: el candado evita
# que dos hilos toquen el fichero a la vez.
_candado = threading.Lock()


def enviar_palabra(palabra: str, fecha: str | None = None) -> str:
    """Envía una palabra a la API. Devuelve "ok", "rechazada" o "sin_servicio"."""
    datos = {"palabra": palabra}
    if fecha is not None:
        datos["fecha"] = fecha

    try:
        respuesta = requests.post(f"{API_URL}/palabras", json=datos, timeout=5)
    except requests.exceptions.RequestException as error:
        logger.error(f"[envio] No se pudo conectar con la API: {error}")
        return "sin_servicio"

    if respuesta.status_code == 200:
        return "ok"
    if respuesta.status_code == 422:  # datos no válidos: reintentar no lo arregla
        logger.warning("[envio] La API ha rechazado una palabra (422)")
        return "rechazada"
    logger.error(f"[envio] La API respondió {respuesta.status_code}")
    return "sin_servicio"


def guardar_sin_enviar(palabra: str) -> None:
    """Añade la palabra al fichero local con la fecha y hora actuales."""
    registro = {"palabra": palabra, "fecha": datetime.now().isoformat(timespec="seconds")}
    with _candado:
        FICHERO.parent.mkdir(exist_ok=True)
        with open(FICHERO, "a", encoding="utf-8") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def reenviar_guardadas() -> None:
    """Envía las palabras guardadas y deja en el fichero solo las que sigan sin salir."""
    with _candado:
        if not FICHERO.exists():
            return

        with open(FICHERO, "r", encoding="utf-8") as f:
            registros = [json.loads(linea) for linea in f if linea.strip()]

        restantes = []
        for i, registro in enumerate(registros):
            if enviar_palabra(registro["palabra"], registro["fecha"]) == "sin_servicio":
                restantes = registros[i:]  # sigue caída: guardamos esta y las siguientes
                break

        if restantes:
            with open(FICHERO, "w", encoding="utf-8") as f:
                for registro in restantes:
                    f.write(json.dumps(registro, ensure_ascii=False) + "\n")
        else:
            FICHERO.unlink()  # todo enviado: borramos el fichero