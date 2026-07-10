# Agent Prompt Optimization Tier List

## Optimization Objective

\[ `\text{Expected Cost}`{=tex} = p\_{in}(S + D + R + T) + p\_{out}O +
p\_{retry}C\_{retry} \]

Where:

-   **S** = Static system/developer prompt
-   **D** = Dynamic user/task input
-   **R** = Retrieved context
-   **T** = Tool definitions exposed to the model
-   **O** = Output tokens
-   **C_retry** = Retry cost

The biggest wins come from reducing repeated input, irrelevant context,
unnecessary tools, and verbose outputs.

------------------------------------------------------------------------

# S Tier --- Highest Impact

## 1. Prompt / Context Caching

**Concepts** - Computer Science: Cache locality, memoization -
Mathematics: Amortized analysis

Keep the beginning of every prompt identical so provider-side prompt
caching can reuse it.

### Best Practices

-   Place all stable instructions first.
-   Never insert timestamps or random IDs before the cached prefix.
-   Split prompts into:

``` text
Stable Cached Prefix
- Identity
- Policies
- Tool rules
- Output schema

Dynamic Suffix
- User request
- Retrieved context
- Runtime data
```

------------------------------------------------------------------------

## 2. Retrieval Instead of Context Stuffing

**Concepts** - Information Retrieval - O(N) → O(k)

Retrieve only the relevant chunks instead of sending an entire knowledge
base.

Pipeline:

``` text
User
 ↓
Intent Classification
 ↓
Retrieve Top-K
 ↓
Re-rank
 ↓
Compress
 ↓
LLM
```

------------------------------------------------------------------------

## 3. Model Routing

**Concepts** - Decision Trees - Mixture of Experts

``` text
Regex
 ↓
Small Model
 ↓
Large Model (only when necessary)
```

Expected Cost:

\[ E\[C\]=p\_{easy}C\_{small}+p\_{hard}C\_{large} \]

------------------------------------------------------------------------

## 4. Dynamic Tool Loading

Only expose the tools required for the current request.

Instead of:

``` text
80 tools
```

Expose:

``` text
Billing
- refund
- invoice
- payment
```

------------------------------------------------------------------------

## 5. Constrain Output

Prefer JSON schemas and explicit output limits.

``` json
{
  "answer": "max 80 words",
  "confidence": "low|medium|high",
  "next_action": "..."
}
```

------------------------------------------------------------------------

# A Tier --- High Impact

## 6. Prompt Compression

Remove duplicated instructions and unnecessary wording.

Keep only instructions that measurably improve output quality.

------------------------------------------------------------------------

## 7. Evaluation-Driven Optimization

Measure:

-   Accuracy
-   Token usage
-   Retry rate
-   Latency
-   Cost per successful task

Optimize using data rather than intuition.

------------------------------------------------------------------------

## 8. Conversation State Compression

Instead of full history:

``` json
{
  "goal": "...",
  "constraints": [],
  "decisions": [],
  "open_questions": [],
  "tool_results": []
}
```

------------------------------------------------------------------------

## 9. Dynamic Few-Shot Retrieval

Retrieve only 1--3 relevant examples instead of embedding many static
examples.

------------------------------------------------------------------------

## 10. Early Exit Logic

Avoid calling an LLM when deterministic logic is sufficient.

``` python
if FAQ:
    return answer

if database_lookup:
    return result

call_llm()
```

------------------------------------------------------------------------

# B Tier --- Medium Impact

## 11. Token-Aware Preprocessing

Remove:

-   HTML
-   CSS
-   Duplicate email chains
-   Base64
-   Logs
-   Signatures

------------------------------------------------------------------------

## 12. Compact Data Structures

Prefer:

``` json
{
  "plan":"premium",
  "renewal":"2026-08-12"
}
```

Instead of long prose.

------------------------------------------------------------------------

## 13. Modular Prompt Components

Load only the prompt modules needed.

``` text
Core
Refund
Billing
Shipping
```

------------------------------------------------------------------------

## 14. Fine-Tuning

Useful only for high-volume repetitive workflows after prompt
optimization.

------------------------------------------------------------------------

# C Tier --- Minor Optimizations

-   Remove filler words.
-   Shorten internal tool names.
-   Store summaries instead of raw traces.
-   Limit retry loops.

------------------------------------------------------------------------

# D Tier --- Low ROI

-   Micro-optimizing wording.
-   Blindly removing examples.

Always validate with evaluations.

------------------------------------------------------------------------

# F Tier --- Avoid

-   One massive universal prompt.
-   Infinite conversation history.
-   Verbose reasoning in production outputs.

------------------------------------------------------------------------

# Recommended Architecture

``` text
User
 │
 ▼
Deterministic Checks
 │
 ▼
Router
 │
 ▼
Retrieve Context
 │
 ▼
Cached Prompt Prefix
 │
 ▼
Dynamic Context
 │
 ▼
LLM
 │
 ▼
Validation
 │
 ▼
Retry (Max 1)
```

------------------------------------------------------------------------

# Optimization Priority

  Priority   Action
  ---------- ----------------------------
  1          Token logging
  2          Stable cached prefix
  3          Model routing
  4          Retrieval budgets
  5          Dynamic tool loading
  6          Output constraints
  7          Conversation summarization
  8          Automated evaluations
  9          Prompt compression
  10         Fine-tuning

------------------------------------------------------------------------

# Mental Models

## Operating System

-   Router = Scheduler
-   Prompt Cache = CPU Cache
-   Retrieval = Virtual Memory
-   Tools = Dynamic Linking
-   Output Schema = Type System
-   Evaluations = Test Suite

## Human Brain

-   Attention selects relevant information.
-   Memory stores compressed summaries.
-   Habits solve repetitive tasks cheaply.
-   Conscious reasoning is reserved for difficult problems.

------------------------------------------------------------------------

# Core Principle

> **The cheapest token is the one you never send.**

The objective is not to make prompts shorter---it is to ensure the model
receives only the **minimum sufficient information** required to
complete the task accurately.