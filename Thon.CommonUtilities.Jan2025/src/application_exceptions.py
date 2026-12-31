import json
from dataclasses import dataclass, field
from typing import Any

from exception_description import flatten_dict

__all__ = [
    "AlertMessageError",
    "AlreadyExistsError",
    "AppErrorBase",
    "AppSystemError",
    "AppTimeoutError",
    "AppValidationError",
    "AuthenticationError",
    "HttpAppErrorBase",
    "NetworkError",
    "NotFoundError",
]


# Names prefixed 'App' deliberately avoid shadowing Python builtins (SystemError, TimeoutError)
# and third-party names (e.g. pydantic.ValidationError).
# eq=False keeps identity-based __eq__/__hash__ so exceptions stay hashable.


# --- Base classes ---
@dataclass(eq=False)
class AppErrorBase(Exception):
    """
    Base class for all structured application errors.

    Inherits from Exception for use in error handling and propagation.
    Provides standard fields: 'message', 'details', and 'inner_exception' for context and serialization.
    Supports exception chaining via 'inner_exception'.
    Used for logging, reporting, and structured error management.
    Does NOT inject stack trace or context; logging helpers handle that.
    """

    message: str = ""
    details: dict[str, Any] = field(default_factory=dict)
    inner_exception: Exception | None = None

    def __post_init__(self) -> None:
        super().__init__(self.message)
        if self.details:
            self.details = flatten_dict(self.details)

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for k, v in self.__dict__.items():
            if v not in ("", {}, None, [], ()):
                if k == "inner_exception" and isinstance(v, Exception):
                    result["inner_exception_type"] = v.__class__.__name__
                    exc_msg = str(v)
                    if exc_msg:
                        result["inner_exception_message"] = exc_msg
                else:
                    result[k] = v
        return result

    def as_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, default=str)

    def __str__(self) -> str:
        return self.as_json()


@dataclass(eq=False)
class HttpAppErrorBase(AppErrorBase):
    http_status: int = 500


# --- AppError group ---
@dataclass(eq=False)
class AlertMessageError(AppErrorBase):
    def __str__(self) -> str:
        return self.message


@dataclass(eq=False)
class AppSystemError(AppErrorBase):
    pass


# --- HttpAppError group ---
@dataclass(eq=False)
class AlreadyExistsError(HttpAppErrorBase):
    http_status: int = 409
    resource_name: str = ""


@dataclass(eq=False)
class AuthenticationError(HttpAppErrorBase):
    http_status: int = 401
    user_id: str = ""
    action: str = ""


@dataclass(eq=False)
class NetworkError(HttpAppErrorBase):
    url: str = ""


@dataclass(eq=False)
class NotFoundError(HttpAppErrorBase):
    http_status: int = 404
    resource_name: str = ""


@dataclass(eq=False)
class AppTimeoutError(HttpAppErrorBase):
    operation: str = ""
    timeout_seconds: float | None = None


@dataclass(eq=False)
class AppValidationError(HttpAppErrorBase):
    http_status: int = 400
    field_name: str = ""
