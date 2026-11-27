FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=10000 \
    LEXICAL_BACKEND=fts \
    RERANKER_BACKEND=cohere

WORKDIR /app

COPY pyproject.toml ./
COPY src ./src

RUN python -m pip install --no-cache-dir . \
    && useradd --uid 1000 --create-home --shell /usr/sbin/nologin app \
    && chown -R 1000:1000 /app

USER 1000:1000

EXPOSE 10000

CMD ["sh", "-c", "uvicorn production_rag.api:app --host 0.0.0.0 --port ${PORT:-10000}"]
