# Importación inteligente

La aplicación funciona sin OpenAI. El importador convencional permanece disponible.

## Local
Instala Ollama desde https://ollama.com y ejecuta:
```sh
ollama pull qwen2.5:3b
pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Community Cloud
Ollama debe ejecutarse en un servidor accesible desde Streamlit. localhost en Streamlit no es tu computador. Usa HTTPS y autenticación; no publiques un servidor Ollama sin protección.

Configura en Secrets (sin eliminar las credenciales Google existentes):
```toml
[ollama]
url = "https://servidor-autorizado.example"
model = "qwen2.5:3b"
token = "TOKEN_DEL_SERVIDOR"
```

El servidor debe aceptar /api/chat y autenticar el token Bearer. No es una clave de OpenAI. No envíes datos personales sin autorización.

En Google Sheets selecciona archivo, pestaña y deportista. Analiza y revisa todas las propuestas antes de guardar. La IA puede equivocarse en fechas, unidades y contexto. La deduplicación IA usa coordenadas por pestaña y no detecta equivalencias con el importador convencional ni cambios de posición de filas. SQLite en Streamlit Cloud no garantiza persistencia. Respalda los datos antes de migrar.

Pruebas: `python -m pytest -q`.
