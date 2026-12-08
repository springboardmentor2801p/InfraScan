FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_DEFAULT_TIMEOUT=1000
ENV PIP_RETRIES=10
ENV MPLCONFIGDIR=/tmp/matplotlib
ENV YOLO_CONFIG_DIR=/tmp/Ultralytics

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install CPU-only PyTorch and TorchVision
RUN pip install --no-cache-dir --timeout=1000 --retries=10 \
    --index-url https://download.pytorch.org/whl/cpu \
    --extra-index-url https://pypi.org/simple \
    torch==2.14.1+cpu torchvision==0.29.1+cpu

# Install remaining backend and AI/ML dependencies
RUN pip install --no-cache-dir --timeout=1000 --retries=10 -r requirements.txt

# Copy backend source code and trained model weights
COPY backend/ ./backend/

# Ensure runtime storage directories exist
RUN mkdir -p \
    /app/backend/uploads \
    /app/backend/processed_images \
    /app/backend/repair_photos \
    /app/backend/instance \
    /app/backend/data

WORKDIR /app/backend

EXPOSE 5000

CMD ["sh", "-c", "mkdir -p /app/backend/data && if [ ! -f /app/backend/data/damage_locations.json ]; then cp /app/backend/damage_locations.json /app/backend/data/damage_locations.json; fi && python wait_for_db.py && exec gunicorn --bind 0.0.0.0:5000 --workers 1 --timeout 300 app:app"]