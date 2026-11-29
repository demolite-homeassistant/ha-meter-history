"""Domain errors for Meter History."""

from __future__ import annotations

ERROR_INVALID = "invalid"
ERROR_NOT_FOUND = "not_found"


class MeterHistoryError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class ValidationError(MeterHistoryError):
    def __init__(self, message: str) -> None:
        super().__init__(ERROR_INVALID, message)


class NotFoundError(MeterHistoryError):
    def __init__(self, message: str) -> None:
        super().__init__(ERROR_NOT_FOUND, message)
