from utils.clasificador_ia import clasificador_IA
from utils.normalizador import normalizar

# Aqui estan las emociones ya conocidas en botones, otras se guardan en otras_emociones.jsonl analizadas
EMOCIONES = {
    "alegre": "positivo",
    "agobiado": "negativo",
    "tranquilo": "positivo",
    "triste": "negativo",
    "indiferente": "neutro",
    "motivado": "positivo",
    "cansado": "negativo",
    "orgulloso": "positivo",
    "enfadado": "negativo",
    "chill": "neutro"
    }

# Las claves pasan por la MISMA función de limpieza que la palabra recibida
_CONOCIDAS = {normalizar(p): s for p, s in EMOCIONES.items()}

def clasificar(palabra: str) -> str:
    """Devuelve 'positivo', 'neutro', 'negativo' o 'pendiente' si aún no se sabe."""
    sentimiento_libreria = _CONOCIDAS.get(normalizar(palabra), "pendiente")

    if sentimiento_libreria == "pendiente":
        sentimiento_ia = clasificador_IA(palabra)
        return sentimiento_ia

    else:
        return sentimiento_libreria