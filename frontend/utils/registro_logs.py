import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

CARPETA_LOGS = Path(__file__).parent.parent / "logs"
FORMATO = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"


def configurar_logs() -> None:
    """Envía los mensajes de Vibra a la terminal y a logs/vibra.log.

    No escribas nunca la palabra de un alumno en un log: junto a la hora podría delatar quién la envió.
    """
    logger = logging.getLogger("vibra")
    if logger.handlers:  # ya configurado: evita mensajes repetidos
        return

    CARPETA_LOGS.mkdir(exist_ok=True)
    # Al llegar a 1 MB empieza un fichero nuevo y conserva los 3 anteriores
    fichero = RotatingFileHandler(
        CARPETA_LOGS / "vibra.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    for salida in (fichero, logging.StreamHandler()):
        salida.setFormatter(logging.Formatter(FORMATO))
        logger.addHandler(salida)
    logger.setLevel(logging.INFO)
