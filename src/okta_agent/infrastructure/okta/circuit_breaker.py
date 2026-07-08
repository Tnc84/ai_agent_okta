import time

from okta_agent.core.exceptions import UpstreamError


class CircuitBreaker:
    """Minimal in-process circuit breaker keyed by upstream name.

    Opens after `threshold` consecutive failures and stays open for
    `reset_seconds`, after which it allows a trial request (half-open).
    """

    def __init__(self, threshold: int, reset_seconds: int) -> None:
        self._threshold = threshold
        self._reset_seconds = reset_seconds
        self._failures: dict[str, int] = {}
        self._opened_at: dict[str, float] = {}

    def before_call(self, name: str) -> None:
        opened_at = self._opened_at.get(name)
        if opened_at is None:
            return
        if time.monotonic() - opened_at < self._reset_seconds:
            raise UpstreamError(f"Circuit open for {name}")
        # half-open: allow a single trial by clearing the open marker.
        self._opened_at.pop(name, None)

    def record_success(self, name: str) -> None:
        self._failures.pop(name, None)
        self._opened_at.pop(name, None)

    def record_failure(self, name: str) -> None:
        count = self._failures.get(name, 0) + 1
        self._failures[name] = count
        if count >= self._threshold:
            self._opened_at[name] = time.monotonic()
