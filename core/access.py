import hmac
import os
import streamlit as st

def require_access():
    try:
        password=st.secrets.get("app_password",os.getenv("APP_PASSWORD",""))
    except FileNotFoundError:
        password=os.getenv("APP_PASSWORD","")
    if not isinstance(password,str) or len(password)<16:
        st.warning("Configura app_password (mínimo 16 caracteres) en Secrets antes de utilizar la aplicación.")
        st.stop()
    if st.session_state.get("access_ok"):
        if st.sidebar.button("Cerrar sesión"):
            st.session_state.clear()
            st.rerun()
        return
    with st.form("access"):
        supplied=st.text_input("Contraseña de acceso",type="password")
        if st.form_submit_button("Ingresar"):
            if hmac.compare_digest(supplied.encode(),password.encode()):
                st.session_state["access_ok"]=True
                st.rerun()
            st.error("Contraseña incorrecta")
    st.stop()
