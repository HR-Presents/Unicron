"""Model-aware context allocation for local intelligence."""

import json
import os
import urllib.request

from dataclasses import dataclass


SAFETY_MARGIN = 256


class ContextBudgetError(RuntimeError):
    pass


def model_base():
    return os.getenv(
        "CIVITAS_LLM_BASE_URL",
        "http://127.0.0.1:42516/v1",
    ).rstrip("/")


def model_name():
    return os.getenv(
        "CIVITAS_LLM_MODEL",
        "unicron-qwen",
    )


def request_json(url, payload=None):
    request = urllib.request.Request(
        url,
        data=(
            json.dumps(payload).encode("utf-8")
            if payload is not None else None
        ),
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(
            request, timeout=15
        ) as response:
            return json.load(response)

    except Exception as error:
        raise ContextBudgetError(
            "Local tokenizer or model unavailable"
        ) from error


def model_capacity():
    result = request_json(model_base() + "/models")

    for model in result.get("data", []):
        if model.get("id") == model_name():
            capacity = model.get("max_model_len")

            if isinstance(capacity, int) and capacity > 0:
                return capacity

    raise ContextBudgetError(
        "Active model capacity unavailable"
    )


def count_messages(messages):
    base = model_base()

    if base.endswith("/v1"):
        base = base[:-3]

    result = request_json(
        base + "/tokenize",
        {
            "model": model_name(),
            "messages": messages,
            "add_generation_prompt": True,
            "chat_template_kwargs": {
                "enable_thinking": False,
            },
        },
    )

    count = result.get("count")

    if not isinstance(count, int) or count < 0:
        raise ContextBudgetError(
            "Invalid tokenizer response"
        )

    return count


@dataclass(frozen=True)
class ContextBudget:
    capacity: int
    output_tokens: int
    safety_margin: int = SAFETY_MARGIN

    def __post_init__(self):
        if (
            self.capacity <= 0
            or self.output_tokens <= 0
            or self.safety_margin < 0
            or self.input_limit <= 0
        ):
            raise ContextBudgetError(
                "Invalid context allocation"
            )

    @property
    def input_limit(self):
        return (
            self.capacity
            - self.output_tokens
            - self.safety_margin
        )

    def inspect(self, messages):
        used = count_messages(messages)

        return {
            "capacity": self.capacity,
            "input_tokens": used,
            "output_reserved": self.output_tokens,
            "safety_margin": self.safety_margin,
            "remaining_input_tokens": (
                self.input_limit - used
            ),
            "fits": used <= self.input_limit,
        }


def create_budget(output_tokens=1024):
    return ContextBudget(
        capacity=model_capacity(),
        output_tokens=output_tokens,
    )


def fit_items(items, render_messages, budget):
    """Fit complete items in priority order."""

    selected = []

    initial = budget.inspect(
        render_messages(selected)
    )

    if not initial["fits"]:
        raise ContextBudgetError(
            "Required prompt exceeds context budget"
        )

    for item in items:
        candidate = selected + [item]

        inspection = budget.inspect(
            render_messages(candidate)
        )

        if inspection["fits"]:
            selected.append(item)

    final = budget.inspect(
        render_messages(selected)
    )

    if not final["fits"]:
        raise ContextBudgetError(
            "Final prompt exceeds context budget"
        )

    final["items_available"] = len(items)
    final["items_included"] = len(selected)
    final["items_omitted"] = (
        len(items) - len(selected)
    )

    return selected, final


def fit_history(system, question, history, budget):
    """Preserve complete recent user/assistant pairs."""

    pairs = []
    pending = None

    for item in history or []:
        role = item.get("role")
        content = item.get("content")

        if not isinstance(content, str):
            pending = None
            continue

        if role == "user":
            pending = {
                "role": "user",
                "content": content,
            }

        elif role == "assistant" and pending:
            pairs.append([
                pending,
                {
                    "role": "assistant",
                    "content": content,
                },
            ])

            pending = None

    def render(selected):
        messages = [
            {"role": "system", "content": system}
        ]

        for pair in reversed(selected):
            messages.extend(pair)

        messages.append({
            "role": "user",
            "content": question,
        })

        return messages

    selected, report = fit_items(
        list(reversed(pairs)),
        render,
        budget,
    )

    return render(selected), report
