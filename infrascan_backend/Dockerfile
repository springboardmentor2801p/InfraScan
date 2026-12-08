FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=2 \
    MPLCONFIGDIR=/tmp/matplotlib \
    YOLO_CONFIG_DIR=/tmp/ultralytics

# Install system dependencies required by OpenCV, PostGIS client, and PyTorch
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first for Docker layer caching
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision && \
    pip install -r requirements.txt

# Copy backend source code and trained / quantized model weights (.pt / .onnx)
COPY . .

# Ensure upload and runtime cache directories exist and are writable by UID 1000 (HF Spaces)
RUN mkdir -p /app/uploads/raw /app/uploads/processed /app/uploads/reports /tmp/matplotlib /tmp/ultralytics && \
    chmod -R 777 /app/uploads /tmp/matplotlib /tmp/ultralytics

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=10s --start-period=35s --retries=3 \
    CMD curl -f http://localhost:${PORT:-7860}/health || exit 1

CMD ["sh", "-c", "python init_docker_db.py && uvicorn main:app --host 0.0.0.0 --port ${PORT:-7860} --workers 1"]