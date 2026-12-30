FROM python:3.12-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch wheels for lightweight, zero-GPU-load local Docker inference
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

COPY services/ai-worker/requirements.txt ./services/ai-worker/requirements.txt
RUN pip install --no-cache-dir opencv-python-headless numpy Pillow PyYAML -r services/ai-worker/requirements.txt

COPY ml ./ml
COPY services/ai-worker ./services/ai-worker

ENV PYTHONPATH=/app/ml:/app/services/ai-worker
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
