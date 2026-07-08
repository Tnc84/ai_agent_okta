import re

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

_INJECTION_PATTERNS = [
    re.compile(r"ignore (all|previous|above) instructions", re.IGNORECASE),
    re.compile(r"disregard (the )?(system|previous) prompt", re.IGNORECASE),
    re.compile(r"you are now", re.IGNORECASE),
    re.compile(r"reveal (your )?(system )?prompt", re.IGNORECASE),
    re.compile(r"act as (an? )?(admin|root|developer mode)", re.IGNORECASE),
    re.compile(r"bypass (the )?(policy|permission|guardrail)", re.IGNORECASE),
]


class Guardrails:
    """Deterministic input guardrails.

    The policy gate is the real authority for authorization; these guardrails
    provide defense-in-depth by sanitizing input and flagging manipulation
    attempts so the orchestrator can refuse to escalate.
    """

    def sanitize(self, message: str) -> str:
        return _CONTROL_CHARS.sub("", message).strip()

    def is_suspicious(self, message: str) -> bool:
        return any(pattern.search(message) for pattern in _INJECTION_PATTERNS)


guardrails = Guardrails()
