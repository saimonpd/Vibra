import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger("vibra.configuracion")

CAMPOS_REGISTRO = ("palabra", "sentimiento", "fecha")
# Valores de example.env: si siguen ahí, es que nadie los ha rellenado
VALORES_DE_EJEMPLO = {"tu_clave_aquí", "tu_clave_de_gemini", "cual_tu_quieras"}


class ErrorConfiguracion(Exception):
    """Falta algo imprescindible: el programa no debe arrancar."""


def comprobar_configuracion(ficheros: list[Path]) -> None:
    """Comprueba lo imprescindible. Reúne todos los problemas y los lanza juntos."""
    load_dotenv()
    problemas = _revisar_variables()
    for fichero in ficheros:
        problemas += _revisar_fichero(fichero)

    if problemas:
        raise ErrorConfiguracion("\n".join(f"  - {p}" for p in problemas))


def _revisar_variables() -> list[str]:
    problemas = []

    clave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not clave or clave in VALORES_DE_EJEMPLO:
        problemas.append("Falta GEMINI_API_KEY en el .env")

    password = os.environ.get("ADMIN_PASSWORD", "").strip()
    if password in VALORES_DE_EJEMPLO:
        problemas.append("ADMIN_PASSWORD es la de example.env, que es pública: cámbiala en el .env")
    elif not password:
        # No es imprescindible: sin contraseña el panel queda cerrado y lo demás funciona
        logger.warning("Falta ADMIN_PASSWORD en el .env: el panel de administrador estará cerrado")

    return problemas


def _revisar_fichero(fichero: Path) -> list[str]:
    """Un fichero que no existe es válido (se crea solo). Uno dañado no."""
    if not os.access(fichero.parent, os.W_OK):
        return [f"No se puede escribir en la carpeta {fichero.parent}"]
    if not fichero.exists():
        return []
    if not os.access(fichero, os.R_OK | os.W_OK):
        return [f"No se puede leer o escribir en {fichero.name}"]

    problemas = []
    with open(fichero, "r", encoding="utf-8") as f:
        for numero, linea in enumerate(f, start=1):
            if linea.strip() and not _es_registro_valido(linea):
                problemas.append(f"{fichero.name}, línea {numero}: registro dañado o incompleto")
    return problemas


def _es_registro_valido(linea: str) -> bool:
    try:
        registro = json.loads(linea)
    except json.JSONDecodeError:
        return False
    return isinstance(registro, dict) and all(isinstance(registro.get(c), str) for c in CAMPOS_REGISTRO)
