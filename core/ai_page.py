import os
import pandas as pd
import streamlit as st
from core.google_sheets import leer_celdas
from core.ai_importer import extract_ai, save_ai
from core.smart_importer import extract_smart

def render_ai(file_id, sheet, athlete_id):
    with st.expander("Importación inteligente (opcional)", expanded=True):
        try:
            cfg = st.secrets.get("ollama", {})
        except FileNotFoundError:
            cfg = {}
        url = cfg.get("url", os.getenv("OLLAMA_URL", "http://127.0.0.1:11434"))
        model = cfg.get("model", "qwen2.5:3b")
        token = cfg.get("token")
        st.caption("Sin OpenAI. Analiza la pestaña seleccionada. Requiere un servidor Ollama accesible.")
        identity = (file_id, sheet, athlete_id)
        if st.button("Detectar automáticamente (sin servidor)"):
            st.session_state.pop("ai_preview", None)
            st.session_state.pop("ai_confirm", None)
            records, warnings = extract_smart(leer_celdas(file_id, sheet))
            st.session_state["ai_preview"] = (identity, records, warnings)
        consent = st.checkbox("Autorizo enviar las celdas de esta pestaña al servidor Ollama configurado.", key="ai_consent")
        identity = (file_id, sheet, athlete_id)
        if st.button("Analizar con IA", disabled=not consent):
            st.session_state.pop("ai_preview", None)
            st.session_state.pop("ai_confirm", None)
            try:
                with st.spinner("Analizando celdas..."):
                    records, warnings = extract_ai(leer_celdas(file_id, sheet), url, model, token)
                st.session_state["ai_preview"] = (identity, records, warnings)
            except Exception:
                st.error("No se pudo analizar la hoja. Comprueba la conexión y el modelo Ollama. Puedes usar el importador convencional.")
        preview = st.session_state.get("ai_preview")
        if preview and preview[0] == identity:
            records, warnings = preview[1:]
            st.write(f"Mediciones propuestas: {len(records)}")
            if warnings:
                st.warning(f"Se descartaron {len(warnings)} propuestas inválidas.")
            if records:
                st.dataframe(pd.DataFrame(records), hide_index=True)
                st.caption("Comprueba fechas, unidades, deportista y valores. Las celdas ya importadas se omiten; no se actualizan automáticamente.")
                confirmed = st.checkbox("Confirmo todas las mediciones propuestas.", key="ai_confirm")
                if st.button("Guardar mediciones revisadas", disabled=not confirmed):
                    try:
                        saved, skipped = save_ai(records, athlete_id, file_id, sheet)
                        st.success(f"Guardadas: {saved}. Omitidas: {skipped}.")
                        st.session_state.pop("ai_preview", None)
                    except Exception:
                        st.error("No se guardaron las mediciones. Revisa la base de datos.")
            else:
                st.info("No se detectaron mediciones válidas.")
