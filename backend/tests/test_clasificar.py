import pytest

from utils.analizador import clasificar
from utils.normalizador import normalizar


@pytest.mark.parametrize("entrada, esperado", [
    ("  Tranquilo ", "tranquilo"),
    ("ÁNIMO", "animo"),
    ("Niño", "niño"),
])
def test_normalizar(entrada, esperado):
    assert normalizar(entrada) == esperado


@pytest.mark.parametrize("palabra, sentimiento", [
    ("Alegre", "positivo"),
    (" CANSADO ", "negativo"),
    ("chill", "neutro"),
    ("nervioso", "pendiente"),
])
def test_clasificar(palabra, sentimiento):
    assert clasificar(palabra) == sentimiento
