# Forge Router

Forge Router is a Python agent pipeline that reads a batch of tasks, classifies each prompt by complexity, routes it to a configured model provider, and writes answers plus token/usage estimates.

By default, the app runs in automatic routing mode. Ollama runs the local `gemma4:e4b` analyzer/final-answer path, and prompts that look too complex or too risky for local execution are routed to Fireworks AI.

The pipeline stages are:

1. Local prompt optimization to reduce prompt length while preserving required details.
2. Local prompt classification.
3. Local complexity estimation.
4. Local answerability/confidence estimation.
5. Local answer generation when confidence is high enough, otherwise Fireworks AI generation.
6. JSON output files with answers, usage, and routing metadata.

## Prerequisites

- Docker Desktop
- Windows PowerShell or Command Prompt
- Internet access for the first Docker build, because the image installs Ollama and pulls the local model
- A Fireworks AI API key when you want online fallback/routing

## Project Structure

```text
.
|-- agent.py                    # Main entrypoint
|-- agent_modules/              # Pipeline, routing, execution, intake, reporting
|-- config/                     # Runtime config, model routing, prompts, API config
|-- input/tasks.json            # Tasks to process
|-- input_test/tasks.json       # Tracked fallback tasks
|-- output/                     # Generated result files
|-- Dockerfile                  # Docker image definition
|-- entrypoint.sh               # Starts Ollama, then runs the agent
|-- run.bat                     # Windows Command Prompt runner
`-- run_track.ps1               # PowerShell runner
```

## Input Format

Put your tasks in `input/tasks.json`.

Each task should be an object with a `task_id` and either `prompt` or `message`:

```json
[
  {
    "task_id": "demo-task",
    "prompt": "Explain what Docker is in one sentence."
  }
]
```

The repository includes fallback sample tasks at `input_test/tasks.json`. If `input/tasks.json` is missing, empty, invalid JSON, or not a JSON array, the agent uses `input_test/tasks.json`.

## Quick Start

Create a `.env` file in the project root before running the agent:

```text
FIREWORKS_API_KEY=your_api_key
FIREWORKS_BASE_URL=https://api.fireworks.ai/inference/v1
FIREWORKS_MODEL=accounts/fireworks/models/minimax-m1
```

From the project root:

```powershell
.\run_track.ps1
```

Or from Command Prompt:

```bat
run.bat
```

These scripts will:

1. Build the Docker image as `forge-router`.
2. Create `input/` and `output/` if needed.
3. Run the container.
4. Mount your local `input/` folder into `/app/input`.
5. Mount your local `output/` folder into `/app/output`.

The first run can take a while because Docker installs Ollama and pulls `gemma4:e4b`.

## Manual Docker Commands

If you prefer to run Docker directly:

```powershell
docker build -t forge-router .
```

```powershell
docker run --rm `
  -v "${PWD}\input:/app/input" `
  -v "${PWD}\output:/app/output" `
  forge-router
```

On macOS/Linux, use:

```sh
docker run --rm \
  -v "$PWD/input:/app/input" \
  -v "$PWD/output:/app/output" \
  forge-router
```

## Outputs

After the run completes, check the `output/` folder:

- `output/results.json` contains the generated answers and route metadata.

Example `results.json`:

```json
[
  {
    "task_id": "demo-task",
    "answer": "Docker is a platform for packaging and running applications in isolated containers.",
    "route": {
      "optimized_prompt": "Explain what Docker is in one sentence.",
      "category": "general",
      "complexity": "small",
      "can_local_answer": true,
      "local_confidence": 0.86,
      "selected_provider": "local",
      "selected_model": "gemma4:e4b"
    }
  }
]
```

## Configuration

Runtime settings live in `config/`.

- `config/system_config.json` controls auto/local/online mode, fallback behavior, model defaults, confidence threshold, Ollama URL, timeout, and retries.
- `config/models.json` maps small, medium, and large tasks to providers and model names.
- `config/system_prompts.json` stores the prompt prefix for each complexity level.
- `config/api_keys.json` stores non-secret provider settings.
- `.env` stores local secrets and runtime overrides. Create it in the project root; it is loaded automatically and ignored by git.

Example `.env`:

```text
FIREWORKS_API_KEY=your_api_key
FIREWORKS_BASE_URL=https://api.fireworks.ai/inference/v1
FIREWORKS_MODEL=accounts/fireworks/models/minimax-m1
```

Useful environment variables:

```text
AGENT_MODE=auto
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=gemma4:e4b
FIREWORKS_API_KEY=your_api_key
FIREWORKS_BASE_URL=https://api.fireworks.ai/inference/v1
FIREWORKS_MODEL=accounts/fireworks/models/minimax-m1
```

The Dockerfile defaults to:

```text
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=gemma4:e4b
```

The provided `run_track.ps1` and `run.bat` scripts pass `.env` into Docker with `--env-file` when the file exists.

## Running Without Docker

Docker is the recommended path because it installs and starts Ollama for you.

To run directly on your machine:

1. Install Python 3.11 or newer.
2. Install Ollama.
3. Pull the configured model:

```powershell
ollama pull gemma4:e4b
```

4. Start Ollama:

```powershell
ollama serve
```

5. In another terminal, install Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

6. Run the agent:

```powershell
python agent.py
```

## Troubleshooting

If Docker build fails while pulling the model, check that Docker Desktop is running and that your network allows access to Ollama downloads.

If no tasks are processed, make sure `input/tasks.json` exists and contains a JSON array.

If outputs are missing, check the container logs for errors and confirm the local `output/` directory is mounted correctly.

If Ollama is unreachable when running without Docker, confirm `ollama serve` is running and that `OLLAMA_BASE_URL` matches your local Ollama URL.
