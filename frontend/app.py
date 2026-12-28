import logging

import streamlit as st

from utils.configuracion import problema_configuracion
from utils.registro_logs import configurar_logs

configurar_logs()
logger = logging.getLogger("vibra.app")

# Configuracion global de pagina
st.set_page_config(
    page_title="Vibra",
    page_icon="🌱",
    layout="centered",
    initial_sidebar_state="expanded",
)

# Sin lo imprescindible no se carga ninguna página
problema = problema_configuracion()
if problema:
    logger.critical(f"Vibra no puede funcionar: {problema}")
    st.error("Vibra no está disponible ahora mismo. Avisa al responsable.")
    st.stop()

es_admin = "admin_password" in st.session_state

# Paginas y rutas
pagina_inicio = st.Page("views/inicio.py", title="Inicio", icon="👋", default=True)
pagina_registro = st.Page("views/registro.py", title="Cuestionario", icon="📝")
pagina_nube = st.Page("views/nube.py", title="Nube", icon="📊")
pagina_revision = st.Page("views/revision.py", title="Revision", icon="🔍")
pagina_acceso = st.Page("views/admin.py", title="Admin", icon="🔒")

# Menu de Navegacion
pg = st.navigation(
    {
        "Menu Principal": [pagina_inicio, pagina_registro],
        "Informacion": [pagina_nube],
        "Admin": [pagina_revision] if es_admin else [pagina_acceso]
    }
)
try:
    pg.run()
except Exception:  # st.stop() y st.rerun() no entran aquí: no heredan de Exception
    logger.exception("Error inesperado en una página")
    st.error("Ha ocurrido un error inesperado. Inténtalo de nuevo o avisa al responsable.")