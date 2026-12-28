import os

from dotenv import load_dotenv


def problema_configuracion() -> str | None:
    """Devuelve qué falla en la configuración, o None si todo está bien."""
    load_dotenv()
    api_url = os.environ.get("API_URL", "").strip()
    if not api_url:
        return "Falta API_URL en el .env"
    if not api_url.startswith(("http://", "https://")):
        return "API_URL debe empezar por http:// o https://"
    return None
