FROM python:3.12-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*

COPY ml/requirements.txt ./ml/requirements.txt
COPY services/ai-worker/requirements.txt ./services/ai-worker/requirements.txt
RUN pip install --no-cache-dir -r ml/requirements.txt -r services/ai-worker/requirements.txt

COPY ml ./ml
COPY services/ai-worker ./services/ai-worker

ENV PYTHONPATH=/app/ml:/app/services/ai-worker
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
