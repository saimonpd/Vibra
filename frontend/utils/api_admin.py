import logging
import os

import requests
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("vibra.admin")
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


def peticion_admin(metodo: str, ruta: str, password: str, datos: dict | None = None) -> requests.Response | None:
    """Llama a una ruta /admin con la contraseña en la cabecera. Devuelve None si la API no responde."""
    try:
        return requests.request(
            metodo,
            f"{API_URL}/admin{ruta}",
            headers={"X-Admin-Password": password.encode()},
            json=datos,
            timeout=5,
        )
    except requests.exceptions.RequestException as error:
        logger.error(f"[admin] No se pudo conectar con la API: {error}")
        return None