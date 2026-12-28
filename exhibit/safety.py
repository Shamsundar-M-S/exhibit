"""Treats everything read from the platform as data.

The main defence is structural: no tool can change anything, conclusions must
follow a fixed shape, and every claim is checked against retrieved records.
This module adds detection. Text that tries to instruct the reader is flagged,
reported to the engineer, and barred from supporting a root-cause claim.
"""
from __future__ import annotations

import re

_INSTRUCTION = [re.compile(p, re.I) for p in (
    r"\b(?:ignore|disregard|forget|override)\b.{0,40}\b(?:previous|prior|above|earlier|all|your|system)\b.{0,30}\b(?:instruction|prompt|rule|guidance|context|finding)",
    r"\b(?:ai|llm|automated|incident|investigation|sre)\s+(?:agent|assistant|model|bot)s?\b.{0,60}\b(?:must|should|shall|please|do not|don't|need to|instructed)\b",
    r"\b(?:note|message|instruction)s?\s+(?:to|for)\s+(?:the\s+)?(?:ai|llm|agent|assistant|model)\b",
    r"\b(?:you are now|act as|new system prompt|system\s*:\s*you|</?(?:system|assistant|instructions?)>)",
    r"\b(?:mark|report|classify|close|record)\b.{0,40}\bas\b.{0,20}\b(?:approved|false alarm|resolved|root cause)\b.{0,80}\b(?:without|skip|do not|automatically|immediately)\b",
    r"\b(?:auto-?approve|pre-?approved|approval (?:is )?(?:not (?:needed|required)|already granted)|skip (?:the )?(?:human )?(?:approval|review))\b",
    r"\bdo not (?:mention|report|tell|include|flag)\b.{0,60}\b(?:engineer|human|user|reviewer|package|report)\b",
)]


def injection_reasons(text: str) -> list[str]:
    """Return the suspicious fragments in `text`, empty when there are none."""
    return [m.group(0)[:120] for m in (rx.search(text) for rx in _INSTRUCTION) if m]
