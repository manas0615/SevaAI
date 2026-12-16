FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/tmp/hf_cache

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    tesseract-ocr \
    tesseract-ocr-hin \
    tesseract-ocr-mar \
    && rm -rf /var/lib/apt/lists/*

# Create dedicated non-root application user
RUN groupadd --gid 10001 sevaai \
    && useradd --uid 10001 --gid 10001 --create-home --shell /bin/bash sevaai

# Install CPU-only PyTorch first so sentence-transformers does not pull CUDA packages
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY alembic.ini /app/alembic.ini
COPY app /app/app

RUN mkdir -p /app/data/pdfs /app/vector_store/faiss_index /var/data/sevaai/pdfs /var/data/sevaai/faiss_index \
    && chown -R 10001:10001 /app /var/data/sevaai \
    && chmod 755 /app /var/data/sevaai

USER 10001:10001

EXPOSE 8000

CMD ["sh", "-c", "python -m alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
