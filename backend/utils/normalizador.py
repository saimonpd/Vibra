import unicodedata

def normalizar(texto: str) -> str:
    """Minúsculas, sin espacios sobrantes y sin tildes (respeta la ñ)."""
    texto = unicodedata.normalize("NFD", texto.strip().lower())
    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn" or c == "\u0303" 
    )
    return unicodedata.normalize("NFC", texto)