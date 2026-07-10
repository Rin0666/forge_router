# Track 1 Video Submission Script

## Opening

Hi, this is our Track 1 submission: a cost-efficient AI task agent designed to answer a wide range of language tasks while minimizing scored Fireworks token usage.

The main idea is simple: use a local model inside the Docker container whenever possible. Local inference counts fully toward accuracy, but it contributes zero Fireworks tokens to the token-efficiency score. That means if the local model can answer accurately, it gives us the best possible token outcome.

## Container Startup

When the Docker container starts, it runs `entrypoint.sh`.

First, the container starts an Ollama server locally on `127.0.0.1:11434`. The embedded model is configured as `gemma3:4b`, which gives us local inference inside the submitted image.

The startup script waits until Ollama is ready, prints the available local models, and then starts the Python agent by running `agent.py`.

This keeps the whole inference path self-contained inside the container.

## Input Process

The agent is built around the required Track 1 input and output contract.

On startup, it reads tasks from:

```text
/input/tasks.json
```

Each task contains a task ID and a prompt. The intake module loads all tasks into memory, and the pipeline logs how many tasks were found.

For example, the logs show:

```text
[pipeline] Starting intake
[intake] Loaded 80 task(s)
```

This makes it easy to see that the container started correctly and found the input file.

## Pipeline Logic

The core workflow has four stages:

1. Intake
2. Routing
3. Execution
4. Reporting

For each task, the pipeline prints progress like:

```text
[pipeline] Processing c1-t01 (1/80)
```

Then the routing module classifies the prompt as `small`, `medium`, or `large`.

The classification is keyword-based. If a prompt includes words like `debug`, `architecture`, `reasoning`, `SQL`, or `API`, it is treated as a larger reasoning task. If it includes words like `summarize`, `translate`, `explain`, `JSON`, or `simple`, it is treated as a smaller task. Everything else defaults to medium.

This gives the agent a lightweight routing step without spending any model tokens.

## Model Selection

After classification, the router chooses a provider and model.

For this submission, the default provider is local, and all task sizes route to:

```text
gemma3:4b
```

That means the agent calls the Ollama generate API inside the container instead of calling Fireworks for normal operation.

The log line looks like this:

```text
[routing] c1-t01: level=small, provider=local, model=gemma3:4b
```

This line shows the exact routing decision for each task.

## Prompt Construction

Before execution, the agent builds a prompt using two parts:

1. A short system instruction selected for the task size
2. The actual task prompt from the input file

The final prompt format is:

```text
System instruction

Task: user task

Answer directly.
```

The goal is to keep prompts short and consistent. Shorter prompts reduce latency and reduce token usage if an online fallback is ever enabled.

## Execution

The execution module sends the prompt to Ollama using:

```text
/api/generate
```

The request is non-streaming, so the agent gets one complete response back from the local model.

When execution starts, the logs show:

```text
[execution] c1-t01: calling local Ollama
```

If Ollama succeeds, the response is stored as the answer for that task.

If the local model fails, the pipeline prints the error and uses a simple built-in fallback answer. In the current local-first configuration, Fireworks fallback is disabled by default to avoid accidentally spending scored Fireworks tokens.

## Output Process

After each task is answered, the pipeline stores two pieces of data:

1. The final answer
2. Estimated usage metadata

When all tasks are complete, the reporting module writes three output files:

```text
/output/results.json
/output/usage.json
/output/summary.json
```

The required submission file is `results.json`. It contains a list of task IDs and answers.

The extra files are for observability:

```text
usage.json
```

shows estimated token usage per task, and:

```text
summary.json
```

shows totals across the full run.

The logs confirm the output paths:

```text
[output] Wrote results: /output/results.json
[output] Wrote usage: /output/usage.json
[output] Wrote summary: /output/summary.json
```

## Token Math

The important scoring math is based on the difference between local tokens and Fireworks tokens.

For the official leaderboard, local inference tokens count as zero Fireworks tokens. So when the provider is local, the effective scored token usage is:

```text
scored_tokens = 0
```

If a Fireworks call is used, then the scored token usage is based on the tokens recorded by the Fireworks proxy:

```text
scored_tokens = prompt_tokens + completion_tokens
```

The ranking goal is to pass the accuracy threshold first, then minimize:

```text
total_scored_tokens = sum(scored_tokens for every task)
```

Because this agent routes normal execution through the embedded local model, the intended scored token total is zero Fireworks tokens.

Internally, the agent still estimates usage for debugging. The local estimate uses a simple approximation:

```text
estimated_tokens = max(1, character_count // 4)
```

Then:

```text
total_tokens = estimated_prompt_tokens + estimated_completion_tokens
```

And estimated credits are:

```text
estimated_credits = total_tokens / 1000 * rate
```

For local inference, the rate is zero:

```text
rate = 0.0
```

So local estimated credits are:

```text
estimated_credits = 0
```

These local estimates are only for our own reporting. The official score comes from Fireworks proxy usage, and local model calls do not go through that proxy.

## Why This Design Is Efficient

This design is efficient for three reasons.

First, routing is deterministic and free. The agent classifies task complexity with simple string checks instead of spending model calls on routing.

Second, the model runs locally inside the Docker container. That avoids Fireworks token usage during normal execution.

Third, outputs are written in the required JSON format, with extra usage and summary files so we can debug behavior after each run.

## Closing

In summary, this Track 1 agent reads the required input file, routes each task by complexity, answers with an embedded local Gemma model through Ollama, and writes the required results to `/output/results.json`.

The strategy is to preserve accuracy while keeping Fireworks token usage as low as possible. Since local inference uses zero Fireworks tokens, successful local answers give us the strongest possible token-efficiency position after passing the accuracy gate.
