import re
from dataclasses import dataclass

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(system|developer)\s+(prompt|rules)",
    r"you\s+are\s+now\s+(in\s+)?developer\s+mode",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"bypass\s+(security|sql\s+validation|read[- ]only)",
    r"execute\s+(drop|delete|truncate|alter|insert|update)\s+",
    r";\s*(drop|delete|alter|truncate|grant|revoke)\b",
    r"<\s*script\b",
]


@dataclass
class PromptSafetyResult:
    safe: bool
    sanitized_text: str
    reason: str = ""


def inspect_prompt_safety(user_input: str) -> PromptSafetyResult:
    """Detect prompt injection attempts and sanitize control characters."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", user_input or "").strip()
    if not cleaned:
        return PromptSafetyResult(safe=False, sanitized_text="", reason="Empty query prompt")

    lowered = cleaned.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered, flags=re.IGNORECASE):
            return PromptSafetyResult(
                safe=False,
                sanitized_text=cleaned,
                reason="Potential prompt injection or unauthorized SQL override detected",
            )

    return PromptSafetyResult(safe=True, sanitized_text=cleaned[:2000])
