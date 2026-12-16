import streamlit as st

from utils.api_admin import peticion_admin

BOTONES = {"positivo": "🟢 Positivo", "neutro": "⚪ Neutro", "negativo": "🔴 Negativo"}

password = st.session_state["admin_password"]


def ejecutar(ruta: str, datos: dict, mensaje: str) -> None:
    """Envía una acción a la API, guarda el aviso y recarga la lista."""
    respuesta = peticion_admin("POST", ruta, password, datos)
    if respuesta is not None and respuesta.status_code == 200:
        st.session_state["aviso"] = mensaje
    elif respuesta is not None and respuesta.status_code == 404:
        st.session_state["aviso"] = "Esa palabra ya no estaba en revisión."
    else:
        st.session_state["aviso"] = "No se ha podido completar la acción."
    st.rerun()


@st.dialog("¿Eliminar esta palabra?")
def confirmar_eliminar(palabra: str) -> None:
    """Ventana de confirmación: borrar no se puede deshacer."""
    st.text(palabra)
    st.warning("Esta acción no se puede deshacer.")
    if st.button("Sí, eliminar"):
        ejecutar("/revision/eliminar", {"palabra": palabra}, "Palabra eliminada.")


st.title("🔎 Palabras sin analizar")

if st.button("Cerrar sesión"):
    del st.session_state["admin_password"]
    st.rerun()

if "aviso" in st.session_state:
    st.info(st.session_state.pop("aviso"))

respuesta = peticion_admin("GET", "/revision", password)

if respuesta is None or respuesta.status_code != 200:
    st.error("No se ha podido cargar la lista. Inténtalo en unos minutos.")
    st.stop()

palabras = respuesta.json()
if not palabras:
    st.success("No hay palabras por revisar. 🎉")

for fila in palabras:
    palabra = fila["palabra"]
    with st.container(border=True):
        st.text(f"{palabra}  (x{fila['cantidad']})")
        columnas = st.columns(4)

        for columna, (sentimiento, etiqueta) in zip(columnas, BOTONES.items()):
            if columna.button(etiqueta, key=f"{sentimiento}_{palabra}", width="stretch"):
                ejecutar(
                    "/revision/clasificar",
                    {"palabra": palabra, "sentimiento": sentimiento},
                    f"Palabra guardada como {sentimiento}.",
                )

        if columnas[3].button("🗑️ Eliminar", key=f"eliminar_{palabra}", width="stretch"):
            confirmar_eliminar(palabra)