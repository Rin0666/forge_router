# Prompt Optimized Agent Video Script

## Opening

This video explains the separate `prompt_optimized_agent.py` implementation for Track 1.

The goal of this version is to show a prompt-efficiency strategy: reduce unnecessary model calls, keep prompts compact, and answer simple tasks with deterministic logic before using a local model.

The guiding principle is:

```text
The cheapest token is the one you never send.
```

## High-Level Idea

The prompt-optimized agent uses a hybrid strategy.

For predictable task categories, it answers directly with lightweight Python logic. For tasks that need model generation, it builds a short category-aware prompt and sends that prompt to the local Ollama model.

This gives the agent two efficiency wins:

1. Some tasks skip model inference entirely.
2. Model prompts are shorter and more targeted when inference is needed.

## Input And Output

Like the main Track 1 agent, this agent reads tasks from:

```text
input/tasks.json
```

Each task has a task ID, a category, and a prompt.

The output directory defaults to:

```text
output/
```

but it can be changed with:

```text
PROMPT_OPTIMIZED_OUTPUT_DIR
```

The agent writes three files:

```text
results.json
usage.json
summary.json
```

`results.json` stores the final answers, `usage.json` stores per-task token estimates, and `summary.json` stores total token and cost estimates.

## Stable Prompt Prefix

The optimized agent starts every model prompt with a stable prefix:

```text
You are a concise assistant. Use the minimum sufficient information needed to answer accurately. Return only the final answer.
```

This prefix is intentionally short and consistent.

The reason is that stable prompt prefixes are easier to cache and reason about. The beginning of the prompt does not change from task to task, while the dynamic task content comes later.

The prompt is structured like this:

```text
Stable instruction
Category
Category-specific instruction
Task
```

This keeps the prompt focused without sending a large universal instruction block every time.

## Category Instructions

The optimized agent includes short instructions for specific categories.

For mathematical reasoning, it says:

```text
Solve briefly and give the final result clearly.
```

For sentiment classification, it asks for positive, negative, or neutral with a short justification.

For text summarisation, it asks for one concise sentence.

For factual knowledge, it asks for a direct short explanation.

The point is that each category gets only the instruction it needs. The agent does not send long instructions for unrelated task types.

## Deterministic Early Exit

Before calling the model, the agent checks whether a task can be answered with deterministic logic.

This is handled by:

```text
should_use_deterministic_logic()
```

The function looks at the task category and prompt text. It enables deterministic handling for categories like:

```text
Mathematical reasoning
Sentiment classification
Text summarisation
Factual knowledge
```

For example, a simple math prompt like:

```text
A shirt costs $48 and is 25% off. What is the sale price?
```

can be answered without a model call.

The math is:

```text
discount = 48 * 0.25 = 12
sale_price = 48 - 12 = 36
```

So the answer is:

```text
$36
```

This saves the full prompt and completion cost for that task.

## Sentiment Logic

For sentiment classification, the agent uses keyword cues.

Positive terms like:

```text
friendly staff
excellent
perfectly
```

return:

```text
Positive
```

Negative terms like:

```text
crashed
unhelpful
frustrating
```

return:

```text
Negative
```

Otherwise, the agent returns:

```text
Neutral
```

This is not meant to replace a large language model for every possible input. It is an optimization for common, simple patterns where deterministic logic is enough.

## Fallback To Local Model

If a task does not match the deterministic path, the agent builds a compact prompt and calls Ollama through:

```text
/api/generate
```

The model and base URL are loaded from the config files:

```text
config/models.json
config/api_keys.json
```

This keeps the model choice configurable.

The important scoring point is that this is still local inference. Since the call goes to Ollama instead of Fireworks, it uses zero Fireworks tokens.

## Token Math

The optimization target can be described as expected cost:

```text
Expected Cost = p_in * input_tokens + p_out * output_tokens + retry_cost
```

In more practical terms:

```text
total_tokens = prompt_tokens + completion_tokens
```

The prompt-optimized agent reduces `prompt_tokens` by using short category-specific prompts.

It reduces `completion_tokens` by asking for only the final answer or one concise sentence.

It reduces both to zero for tasks answered by deterministic logic, because no model request is needed.

The local debug token estimate is:

```text
token_count = number of non-whitespace word chunks
```

That estimate is used for comparing agent behavior, but official Fireworks token scoring only counts tokens routed through `FIREWORKS_BASE_URL`.

Because this agent uses deterministic logic or local Ollama inference, its estimated cost is:

```text
0.0
```

## Comparison Results

The comparison report shows the prompt-optimized agent running on 80 tasks across the same categories as the other agents.

The control agent used:

```text
16897 estimated tokens
```

The main Track 1 agent used:

```text
4412 estimated tokens
```

The prompt-optimized agent used:

```text
5600 estimated tokens
```

These numbers are local estimates for development comparison. The key point is that the prompt-optimized agent shows how much the prompt design and early exits affect total work.

## Why This Matters

The optimized agent demonstrates three prompt-engineering ideas.

First, use deterministic logic before calling a model.

Second, route tasks by category so each task receives only relevant instructions.

Third, constrain outputs so the model does not spend tokens on unnecessary explanation.

This approach is especially useful for Track 1 because the final ranking rewards accuracy first, then token efficiency.

## Closing

In summary, `prompt_optimized_agent.py` is a separate experimental agent focused on reducing unnecessary model usage.

It reads the same task format, applies deterministic early exits, builds compact category-aware prompts only when needed, uses local Ollama inference, and writes results plus usage summaries.

The main lesson is that token efficiency comes from architecture as much as model choice: skip easy calls, keep prompts short, and reserve model reasoning for tasks that actually need it.
