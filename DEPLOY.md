# Despliegue de SportLab

## Streamlit Community Cloud
Usa app.py y requirements.txt. Configura app_password en Secrets junto con las credenciales Google. La contraseña debe tener al menos 16 caracteres. No publiques secretos en GitHub.
SQLite local no garantiza persistencia en este servicio: descarga respaldos privados regularmente. No uses datos reales hasta verificar privacidad y almacenamiento.

## Servidor propio con Docker
Crea .streamlit/secrets.toml localmente con los secretos necesarios, nunca en GitHub. Ejecuta:
```sh
docker compose up --build -d
```
Abre http://localhost:8501. El volumen sportlab_data conserva SQLite al recrear el contenedor. No ejecutes docker compose down -v si quieres conservar datos.
Para acceso remoto utiliza un proxy HTTPS autenticado y un servidor administrado. No expongas SQLite ni Ollama públicamente.
SPORTLAB_DB_PATH permite elegir una ruta en un disco persistente. Un volumen no sustituye respaldos externos. Usa una sola instancia de la aplicación para SQLite.
Ollama es opcional y requiere una dirección accesible desde el contenedor; localhost dentro del contenedor no es el equipo anfitrión.

Antes de migrar, exporta los datos de la instalación original y restaura en una base vacía. Comprueba los recuentos y conserva el original.
