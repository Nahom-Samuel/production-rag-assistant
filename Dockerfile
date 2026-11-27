FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860 \
    HF_HOME=/app/.cache/hf

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY src ./src

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && python -m pip install --no-cache-dir .

RUN mkdir -p /app/.cache/hf \
    && python -c "from sentence_transformers import CrossEncoder; CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')" \
    && useradd --uid 1000 --create-home --shell /usr/sbin/nologin app \
    && chown -R 1000:1000 /app

USER 1000:1000

EXPOSE 7860

CMD ["sh", "-c", "uvicorn production_rag.api:app --host 0.0.0.0 --port ${PORT:-7860}"]
