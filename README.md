# Forge Router

Forge Router is a Python agent pipeline that reads a batch of tasks, classifies each prompt by complexity, routes it to a configured model provider, and writes answers plus token/usage estimates.

By default, the app runs locally in Docker with Ollama and the `gemma3:4b` model.

## Prerequisites

- Docker Desktop
- Windows PowerShell or Command Prompt
- Internet access for the first Docker build, because the image installs Ollama and pulls the local model

## Project Structure

```text
.
|-- agent.py                    # Main entrypoint
|-- agent_modules/              # Pipeline, routing, execution, intake, reporting
|-- config/                     # Runtime config, model routing, prompts, API config
|-- input/tasks.json            # Tasks to process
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

The repository already includes a larger sample task file at `input/tasks.json` and a minimal example at `sample_input.json`.

## Quick Start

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

The first run can take a while because Docker installs Ollama and pulls `gemma3:4b`.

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

- `output/results.json` contains the generated answers.
- `output/usage.json` contains per-task provider, model, token, and credit estimates.
- `output/summary.json` contains total task and usage summaries.

Example `results.json`:

```json
[
  {
    "task_id": "demo-task",
    "answer": "Docker is a platform for packaging and running applications in isolated containers."
  }
]
```

## Configuration

Runtime settings live in `config/`.

- `config/system_config.json` controls local/online mode, fallback behavior, Ollama URL, timeout, and retries.
- `config/models.json` maps small, medium, and large tasks to providers and model names.
- `config/system_prompts.json` stores the prompt prefix for each complexity level.
- `config/api_keys.json` can store provider settings, but environment variables are preferred for secrets.

Useful environment variables:

```text
AGENT_MODE=local
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=gemma3:4b
FIREWORKS_API_KEY=your_api_key
FIREWORKS_BASE_URL=https://api.fireworks.ai/inference/v1
```

The Dockerfile defaults to:

```text
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=gemma3:4b
```

## Running Without Docker

Docker is the recommended path because it installs and starts Ollama for you.

To run directly on your machine:

1. Install Python 3.11 or newer.
2. Install Ollama.
3. Pull the configured model:

```powershell
ollama pull gemma3:4b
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
