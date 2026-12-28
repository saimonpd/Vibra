import logging
import os
from datetime import date

import requests
import streamlit as st
from dotenv import load_dotenv

from utils.grafico_nube import generar_nube

load_dotenv()
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
MIN_PALABRAS = 5  # por debajo de esto la nube se ve pobre


def obtener_conteo(dia: str | None = None) -> list[dict] | None:
    """Devuelve el conteo de un día (AAAA-MM-DD) o de todos si dia es None.
    Si no se pudo obtener, devuelve None."""
    try:
        # Si dia es None, requests no añade el parámetro a la URL
        respuesta = requests.get(f"{API_URL}/conteo", params={"dia": dia}, timeout=5)
        respuesta.raise_for_status()  # convierte 4xx/5xx en excepción
        return respuesta.json()
    except requests.exceptions.RequestException as error:
        logging.getLogger("vibra.nube").error(f"[nube] No se pudo obtener el conteo: {error}")
        return None


def elegir_dia() -> str | None:
    """Pinta el selector y devuelve el día elegido, o None para verlos todos."""
    vista = st.radio("¿Qué quieres ver?", ["General", "Hoy", "Otro día"], horizontal=True)

    if vista == "General":
        return None
    if vista == "Hoy":
        return date.today().isoformat()

    # Solo se llega aquí con "Otro día": por eso el calendario no sale en las demás
    fecha = st.date_input("Elige el día", max_value=date.today(), format="DD/MM/YYYY")
    return fecha.isoformat()


st.title("☁️ Nube de palabras")

dia = elegir_dia()
conteo = obtener_conteo(dia)

if conteo is None:
    st.error("El servicio no está disponible ahora mismo. Inténtalo en unos minutos.")
elif len(conteo) == 0:
    if dia is None:
        st.info("Todavía no hay palabras registradas.")
    else:
        st.info("No hay palabras registradas ese día.")
else:
    total = sum(fila["cantidad"] for fila in conteo)
    if total < MIN_PALABRAS:
        st.caption(f"Solo hay {total} respuestas: la nube mejorará cuando haya más.")

    figura = generar_nube(conteo)

    st.pyplot(figura)
    st.caption(f"Total de respuestas: {total}  ·  🟢 Positivo  ⚪ Neutro  🔴 Negativo")