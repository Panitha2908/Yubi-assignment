"""Domain exceptions with clear HTTP status semantics."""

from __future__ import annotations


class VigilError(Exception):
    """Base application error."""

    status_code: int = 400

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        if status_code is not None:
            self.status_code = status_code
        self.message = message


class DuplicateCallError(VigilError):
    status_code = 409


class RuleNotFoundError(VigilError):
    status_code = 404


class CallNotFoundError(VigilError):
    status_code = 404


class MalformedConversationError(VigilError):
    status_code = 422


class LedgerIntegrityError(VigilError):
    status_code = 500
