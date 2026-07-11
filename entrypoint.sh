#!/bin/sh
set -eu

echo "[local-model] Starting Ollama with model ${OLLAMA_MODEL:-gemma4:e4b}"
ollama serve &
OLLAMA_PID="$!"

cleanup() {
    kill "$OLLAMA_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

READY=0
for attempt in $(seq 1 30); do
    if curl -fsS "${OLLAMA_BASE_URL:-http://127.0.0.1:11434}/api/tags" >/dev/null 2>&1; then
        READY=1
        break
    fi
    echo "[local-model] Waiting for Ollama (${attempt}/30)"
    sleep 1
done

if [ "$READY" -ne 1 ]; then
    echo "[local-model] Ollama did not become ready in time"
    exit 1
fi

echo "[local-model] Ollama is ready"
ollama list

python agent.py
