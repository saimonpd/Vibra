import logging

from database.repository.palabras_repository import RepositorioPalabras
from utils.clasificador_ia import clasificador_IA

logger = logging.getLogger("vibra.pendientes")

SENTIMIENTOS_VALIDOS = {"positivo", "neutro", "negativo"}
MAX_LLAMADAS_IA = 15 


def procesar_pendientes(
    repo: RepositorioPalabras,
    repo_pendientes: RepositorioPalabras,
    max_llamadas: int = MAX_LLAMADAS_IA,
) -> dict:
    """Analiza con la IA las palabras pendientes y mueve al historial las resueltas."""

    # 1 - Leer todos los registros de pendientes.jsonl
    registros = repo_pendientes.obtener_por_dia()

    # 2 - Quedarnos solo con los que esperan a la IA (los "no_emocion" esperan a una persona)
    esperando = [r for r in registros if r["sentimiento"] == "pendiente"]
    if not esperando:
        return {"analizadas": 0, "movidas": 0, "revision_manual": 0}

    # Palabras sin repetir, respetando el orden de llegada: si "futbol" está 3 veces,
    # se llama a la IA UNA sola vez. Como máximo 'max_llamadas' por ronda.
    palabras_unicas = list(dict.fromkeys(r["palabra"] for r in esperando))[:max_llamadas]

    # 3a - Preguntar a la IA
    resultados: dict[str, str] = {}
    for palabra in palabras_unicas:
        try:
            resultados[palabra] = clasificador_IA(palabra)
        except Exception as error:
            # Si Gemini falla, lo más probable es que falle con todas:
            # paramos esta ronda y el resto se reintenta en el siguiente minuto.
            logger.error(f"[pendientes] Error de la IA, se reintentará: {error}")
            break

    inesperadas = [r for r in resultados.values() if r not in SENTIMIENTOS_VALIDOS | {"no_emocion"}]
    if inesperadas:
        logger.warning(f"[pendientes] La IA dio {len(inesperadas)} respuesta(s) no válida(s): siguen pendientes")

    # 3b - Decidir qué hacer con cada registro
    procesados: set[tuple[str, str]] = set()   # (palabra, fecha) ya movidos al historial
    a_revision: set[tuple[str, str]] = set()   # (palabra, fecha) que pasan a "no_emocion"

    for r in esperando:
        resultado = resultados.get(r["palabra"])  # None si no llegó a analizarse
        clave = (r["palabra"], r["fecha"])

        if resultado in SENTIMIENTOS_VALIDOS:
            # PRIMERO guardamos en el historial, con la fecha ORIGINAL...
            repo.guardar(palabra=r["palabra"], sentimiento=resultado, fecha=r["fecha"])
            procesados.add(clave)
        elif resultado == "no_emocion":
            a_revision.add(clave)
        # cualquier otro caso (error, None, "pendiente") → se queda como está

    # 4 - ...y DESPUÉS los quitamos de la cola.
    # No escribimos la lista que leímos en el paso 1: dentro de 'modificar' se vuelve a leer
    # el fichero, así que las palabras que llegaron mientras esperábamos a Gemini no se pierden.
    def actualizar_cola(actuales: list[dict]) -> list[dict]:
        nuevos = []
        for r in actuales:
            clave = (r["palabra"], r["fecha"])
            if clave in procesados:
                continue                       # ya está en el historial: fuera de la cola
            if clave in a_revision:
                r["sentimiento"] = "no_emocion"  # se queda, pero esperando a una persona
            nuevos.append(r)
        return nuevos

    if procesados or a_revision:
        repo_pendientes.modificar(actualizar_cola)

    return {
        "analizadas": len(resultados),
        "movidas": len(procesados),
        "revision_manual": len(a_revision),
    }