import os
import secrets

from dotenv import load_dotenv
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

load_dotenv()

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

# Le dice a FastAPI en qué cabecera viene la contraseña (y añade el botón "Authorize" en /docs)
cabecera_admin = APIKeyHeader(name="X-Admin-Password", auto_error=False)


def comprobar_admin(recibida: str | None = Security(cabecera_admin)) -> None:
    """Corta la petición si la contraseña de administrador no es correcta."""
    if not ADMIN_PASSWORD:
        raise HTTPException(status_code=503, detail="Acceso de administrador sin configurar")

    if not secrets.compare_digest((recibida or "").encode(), ADMIN_PASSWORD.encode()):
        raise HTTPException(status_code=401, detail="Contraseña incorrecta")