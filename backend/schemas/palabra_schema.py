from pydantic import BaseModel, Field, NaiveDatetime
from typing import Literal

class Entrada(BaseModel):
    palabra: str = Field(..., min_length=1, max_length=30)

class EntradaGuardada(Entrada):
    palabra: str
    sentimiento: str
    fecha: str

class ConteoPalabra(BaseModel):
    """Una fila del resultado: una palabra con su sentimiento y cuántas veces se repite."""
    palabra: str
    sentimiento: str
    cantidad: int
    fecha: str  # fecha del último registro de esa palabra

class PalabraRevision(BaseModel):
    """Una palabra que espera revisión."""
    palabra: str
    cantidad: int

class ClasificacionManual(Entrada):
    """Lo que envía el panel: la palabra y el sentimiento elegido a mano."""
    sentimiento: Literal["positivo", "neutro", "negativo"]

class EntradaConFecha(Entrada):
    fecha: NaiveDatetime | None = None