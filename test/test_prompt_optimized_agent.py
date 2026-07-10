from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prompt_optimized_agent import build_prompt, generate_answer, should_use_deterministic_logic


def test_build_prompt_includes_cached_prefix_and_output_constraint():
    task = {"category": "Mathematical reasoning", "prompt": "What is 35% of 240?"}
    prompt = build_prompt(task)
    assert "minimum sufficient information" in prompt.lower()
    assert "return only the final answer" in prompt.lower()
    assert "What is 35% of 240?" in prompt


def test_generate_answer_handles_simple_math():
    task = {"category": "Mathematical reasoning", "prompt": "What is 35% of 240?"}
    answer = generate_answer(task)
    assert "84" in answer


def test_simple_tasks_use_deterministic_logic():
    task = {"category": "Sentiment classification", "prompt": "The app crashed twice and the support team was unhelpful."}
    assert should_use_deterministic_logic(task) is True
