FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY core ./core
RUN useradd --create-home --uid 10001 sportlab && mkdir /data && chown sportlab:sportlab /data
USER sportlab
ENV SPORTLAB_DB_PATH=/data/rendimiento.sqlite3
EXPOSE 8501
VOLUME ["/data"]
CMD ["streamlit","run","app.py","--server.address=0.0.0.0","--server.port=8501"]
