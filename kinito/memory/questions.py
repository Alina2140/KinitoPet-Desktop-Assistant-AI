"""Interactive memory question specs."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import Literal

SAVE_AS_NOTE = "note"
SAVE_AS_VERIFY_PREFIX = "verify:"

_OPEN_STARTERS = re.compile(
    r"^(what|which|where|when|how|why|who|if|tell me|describe|name)\b",
    re.IGNORECASE,
)
_YES_NO_STARTERS = re.compile(
    r"^(is|are|am|do|does|did|have|has|had|can|could|will|would|should|"
    r"may|might|was|were|aren't|isn't|don't|doesn't|still|been|got|thinking|same)\b",
    re.IGNORECASE,
)
_OPEN_REQUESTS = re.compile(
    r"^(can|could|would|will)\s+you\s+(?:please\s+)?"
    r"(?:tell|describe|explain|list|name|share|give)\b",
    re.IGNORECASE,
)


def coerce_question_ui(question: str, ui: str) -> Literal["textbox", "yes_no"]:
    """Force textbox when the question cannot sensibly be answered yes/no."""
    if not ui or ui.strip().lower() != "yes_no" or question.count("?") != 1:
        return "textbox"
    parts = re.split(r"(?<=[.!?])\s+|[—–]\s*|:\s+", question.strip())
    lower = next((part for part in parts if "?" in part), question).strip().lower()
    lower = lower.strip("\"'“”‘’ ")
    lower = re.sub(r"^(?:hey|hi|hello)(?:\s+[^,!?]+)?,\s*", "", lower)
    if "would you rather" in lower or "would you prefer" in lower:
        return "textbox"
    if _OPEN_STARTERS.match(lower) or _OPEN_REQUESTS.match(lower):
        return "textbox"
    # A-or-B choice questions need a typed answer, not Yes/No.
    if " or " in lower:
        return "textbox"
    if _YES_NO_STARTERS.match(lower) and "rather" not in lower:
        return "yes_no"
    return "textbox"


@dataclass(frozen=True)
class MemoryQuestion:
    """A user-facing question with UI and persistence metadata."""

    question: str
    ui: Literal["textbox", "yes_no"]
    topic: str
    save_as: str = SAVE_AS_NOTE
    # For multi-value verify questions: the specific item that was mentioned.
    context_value: str | None = None


def verify_fact_key(save_as: str) -> str | None:
    """Return the fact key when *save_as* is a verification target, else None."""
    if not save_as.startswith(SAVE_AS_VERIFY_PREFIX):
        return None
    key = save_as[len(SAVE_AS_VERIFY_PREFIX) :].strip()
    return key or None


def normalize_memory_question_ui(spec: MemoryQuestion) -> MemoryQuestion:
    if verify_fact_key(spec.save_as) is not None:
        return spec
    ui = coerce_question_ui(spec.question, spec.ui)
    return spec if ui == spec.ui else replace(spec, ui=ui)


def save_as_verify(fact_key: str) -> str:
    """Build a save_as value that marks a yes/no fact-verification question."""
    return f"{SAVE_AS_VERIFY_PREFIX}{fact_key.strip()}"
