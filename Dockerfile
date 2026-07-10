FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV OLLAMA_BASE_URL=http://127.0.0.1:11434
ENV OLLAMA_MODEL=gemma3:4b

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates zstd \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL https://ollama.com/install.sh | sh

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

RUN set -eux; \
    ollama serve & \
    OLLAMA_PID=$!; \
    sleep 5; \
    ollama pull "${OLLAMA_MODEL}"; \
    kill "${OLLAMA_PID}"; \
    wait "${OLLAMA_PID}" || true

COPY . .

RUN mkdir -p input output /input /output
RUN chmod +x /app/entrypoint.sh

CMD ["/app/entrypoint.sh"]
