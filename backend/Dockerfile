FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install Python dependencies first for better layer caching
COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy backend application source, bundled leaf model, and non-secret seed files
COPY app ./app
COPY models ./models
COPY scripts ./scripts

# Runtime leaf image directory & optional mounted model directory
RUN mkdir -p /app/storage/leaf_images /app/secrets

ENV HOST=0.0.0.0 \
    PORT=8000 \
    LOCAL_IMAGE_STORAGE_DIR=/app/storage/leaf_images

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
