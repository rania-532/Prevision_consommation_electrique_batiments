FROM python:3.12-slim
WORKDIR /app
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt
COPY maintai ./maintai
COPY corpus ./corpus
ENV MAINTAI_CORPUS_DIR=/app/corpus
ENV MAINTAI_DATA_PATH=/app/data/sensors.csv MAINTAI_MODELS_DIR=/app/models
RUN useradd --create-home app
USER app
EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
