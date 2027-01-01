from typing import Any, NoReturn

from application_exceptions import (
    AlreadyExistsError,
    AppError,
    AppValidationError,
    AuthenticationError,
    NetworkError,
    NotFoundError,
)

__all__ = [
    "map_azure_client_authentication_error",
    "map_azure_http_response_error",
    "map_azure_resource_error",
    "map_azure_resource_exists_error",
    "map_azure_resource_not_found_error",
    "map_azure_service_request_error",
    "map_azure_service_response_error",
    "map_azure_value_type_error",
]


def _azure_details(ex: Exception, failure: str) -> dict[str, Any]:
    """The `details` for a translated exception: the failure message plus the Azure error and status codes, if any."""
    details: dict[str, Any] = {"failure": str(failure)}
    error_code = getattr(ex, "error_code", None)
    status_code = getattr(ex, "status_code", None)
    if error_code is not None:
        details["azure_error_code"] = str(error_code)
    if status_code is not None:
        details["status_code"] = str(status_code)
    return details


def map_azure_resource_error(ex: Exception, failure: str) -> NoReturn:
    raise AppError(message=f"AzureMessage: {ex!s}", details=_azure_details(ex, failure), inner_exception=ex) from ex


def map_azure_value_type_error(ex: Exception, failure: str) -> NoReturn:
    raise AppValidationError(message=f"{failure} {ex!s}", details={"failure": str(failure)}, inner_exception=ex) from ex


def map_azure_client_authentication_error(ex: Exception, failure: str) -> NoReturn:
    raise AuthenticationError(
        message=f"AzureMessage: {ex!s}", details={"failure": str(failure)}, inner_exception=ex, http_status=401
    ) from ex


def _status_or_default(ex: Exception, default: int) -> int:
    """The HTTP status code carried by the Azure exception, or `default` if it has none; for map_azure_http_response_error."""
    status_code = getattr(ex, "status_code", None)
    return status_code if isinstance(status_code, int) else default


def map_azure_http_response_error(ex: Exception, failure: str) -> NoReturn:
    raise NetworkError(
        message=f"AzureMessage: {ex!s}",
        details=_azure_details(ex, failure),
        inner_exception=ex,
        http_status=_status_or_default(ex, 500),
    ) from ex


def map_azure_resource_exists_error(ex: Exception, failure: str) -> NoReturn:
    raise AlreadyExistsError(
        message=f"Resource already exists: {ex!s}",
        details=_azure_details(ex, failure),
        inner_exception=ex,
        http_status=409,
    ) from ex


def map_azure_resource_not_found_error(ex: Exception, failure: str) -> NoReturn:
    raise NotFoundError(
        message=f"Resource not found: {ex!s}", details=_azure_details(ex, failure), inner_exception=ex, http_status=404
    ) from ex


def map_azure_service_request_error(ex: Exception, failure: str) -> NoReturn:
    raise NetworkError(
        message=f"Network/Connectivity error: {ex!s}", details={"failure": str(failure)}, inner_exception=ex
    ) from ex


def map_azure_service_response_error(ex: Exception, failure: str) -> NoReturn:
    raise NetworkError(
        message=f"Azure server-side error: {ex!s}", details={"failure": str(failure)}, inner_exception=ex
    ) from ex
