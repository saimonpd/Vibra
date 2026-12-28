import logging

import streamlit as st

from utils.api_admin import peticion_admin

st.title("🔐 Acceso admin")

with st.form("acceso_admin"):
    password = st.text_input("Contraseña", type="password")
    enviado = st.form_submit_button("Entrar")

if enviado:
    # Quien decide si es correcta es el backend, no Streamlit
    respuesta = peticion_admin("GET", "/revision", password)

    if respuesta is None:
        st.error("El servicio no está disponible ahora mismo.")
    elif respuesta.status_code == 200:
        st.session_state["admin_password"] = password
        st.rerun()  # vuelve a ejecutar app.py, que ahora mostrará el menú Admin
    elif respuesta.status_code == 401:
        st.error("Contraseña incorrecta.")
    else:
        st.error("El acceso de administrador no está disponible.")
        logging.getLogger("vibra.admin").error(f"[admin] Error {respuesta.status_code}: {respuesta.text}")