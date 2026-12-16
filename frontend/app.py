import streamlit as st

# Configuracion global de pagina
st.set_page_config(
    page_title="Vibra",
    page_icon="🌱",
    layout="centered",
    initial_sidebar_state="expanded",
)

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
pg.run()