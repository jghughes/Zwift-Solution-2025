import os
import re

from application_exceptions import AlertMessageError
from file_path_validation import (
    validate_file_extension_present,
    validate_ntfs_filename_format,
    validate_unix_filename_format,
)

azure_container_name_pattern = r"[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])?"
AZURE_BLOB_ENDPOINT_PATTERN = r"[a-z0-9\-]+\.blob_name\.core\.windows\.net"
BLOB_NAME_INVALID_CHARS = ("\\", "?", "#", "%")
BLOB_NAME_MIN_LENGTH = 1
BLOB_NAME_MAX_LENGTH = 1024


def validate_azure_storage_blob_name(blob_name: str) -> tuple[bool, str | None]:
    """
    Validates the blob_name for Azure Blob Storage.
    Returns (True, None) if valid, or (False, error_message) if invalid.
    Pattern and error reporting matches  validate_ntfs_filename_format().
    """
    if not blob_name.strip():
        return False, "Error: blob_name parameter is empty or whitespace."
    if not (BLOB_NAME_MIN_LENGTH <= len(blob_name) <= BLOB_NAME_MAX_LENGTH):
        return False, f"Error: blob_name must be between {BLOB_NAME_MIN_LENGTH} and {BLOB_NAME_MAX_LENGTH} characters."
    for c in BLOB_NAME_INVALID_CHARS:
        if c in blob_name:
            return False, f"Error: blob_name contains invalid character '{c}'."
    filename = os.path.basename(blob_name)
    valid_ntfs, ntfs_error = validate_ntfs_filename_format(filename)
    if not valid_ntfs:
        return False, f"Error: {ntfs_error} The blob_name is [{filename}]"
    valid_unix, unix_error = validate_unix_filename_format(filename)
    if not valid_unix:
        return False, f"Error: {unix_error} The blob_name is [{filename}]"
    has_extension, _ = validate_file_extension_present(filename)
    if not has_extension:
        return False, f"Error: blob_name must include a file extension. The blob_name is [{filename}]"
    return True, None


def validate_azure_storage_container_name(container_name: str) -> tuple[bool, str | None]:
    """
    Validates the Azure Blob Storage container_name.
    Returns (True, None) if valid, or (False, error_message) if invalid.
    Pattern and error reporting matches  validate_ntfs_filename_format().
    """
    if not container_name.strip():
        return False, "Error: container_name parameter is empty or whitespace."
    azure_container_name_pattern = r"[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])?"
    if not re.fullmatch(azure_container_name_pattern, container_name):
        return False, "Error: container_name is not valid per Azure naming rules."
    return True, None


def validate_azure_storage_account_name(account_name: str) -> tuple[bool, str | None]:
    """
    Validates the Azure Blob Storage storage_account_name.
    Returns (True, None) if valid, or (False, error_message) if invalid.
    Pattern and error reporting matches  validate_ntfs_filename_format().
    """
    azure_account_name_pattern = r"^[a-z0-9]{3,24}$"
    account_name = account_name.strip()
    if not account_name:
        return False, "Error: account_name parameter is empty or whitespace."
    if not re.fullmatch(azure_account_name_pattern, account_name):
        return False, (
            "Error: account_name is not valid per Azure storage account naming rules "
            "(3-24 lowercase letters or digits, no dashes or special characters)."
        )
    return True, None


def _find_blob_name_error(blob_name: str) -> str | None:
    """
    Validates the blob_name name for Azure Blob Storage, for throw_if_blob_name_is_invalid.
    Ensures it is a valid NTFS and Unix filename, includes an extension,
    is within allowed length, and does not contain reserved URL characters.
    Returns an error message string if invalid, or None if the name is valid.
    """
    if not blob_name.strip():
        return "Error: Invalid blob_name parameter."
    if not (BLOB_NAME_MIN_LENGTH <= len(blob_name) <= BLOB_NAME_MAX_LENGTH):
        return f"Error: blob_name must be between {BLOB_NAME_MIN_LENGTH} and {BLOB_NAME_MAX_LENGTH} characters."
    if any(c in blob_name for c in BLOB_NAME_INVALID_CHARS):
        return "Error: blob_name contains invalid characters."
    filename = os.path.basename(blob_name)
    valid_ntfs, _ = validate_ntfs_filename_format(filename)
    if not valid_ntfs:
        return "Error: blob_name is not a valid NTFS filename."
    valid_unix, _ = validate_unix_filename_format(filename)
    if not valid_unix:
        return "Error: blob_name is not a valid Unix filename."
    has_extension, _ = validate_file_extension_present(filename)
    if not has_extension:
        return "Error: blob_name must include a file extension."
    return None


def throw_if_blob_name_is_invalid(blob_name: str) -> None:
    """
    Validates the blob_name name and raises an exception if invalid.
    :param blob_name: The name of the blob_name to validate.
    :raises AlertMessageError: If the blob_name name is invalid.
    """
    error_message = _find_blob_name_error(blob_name)
    if error_message:
        raise AlertMessageError(message=error_message)


def _find_container_name_error(container_name: str) -> str | None:
    """
    Validates the Azure Blob Storage container_name name, for throw_if_container_name_is_invalid.
    Returns an error message string if invalid, or None if the name is valid.
    """
    if not container_name.strip():
        return "Error: Invalid container_name parameter. Parameter is empty."
    if not re.fullmatch(azure_container_name_pattern, container_name):
        return "Error: container_name is not valid per Azure naming rules."
    return None


def throw_if_container_name_is_invalid(container_name: str) -> None:
    """
    Validates the container_name name and raises an exception if invalid.
    :param container_name: The name of the container_name to validate.
    :raises AlertMessageError: If the container_name name is invalid.
    """
    error_message = _find_container_name_error(container_name)
    if error_message:
        raise AlertMessageError(message=error_message)


def _find_account_name_error(account_name: str) -> str | None:
    """
    Validates the Azure Blob Storage storage_account_name, for throw_if_account_name_is_invalid.
    Returns an error message string if invalid, or None if the name is valid.
    """
    if not account_name.strip():
        return "Error: Invalid account_name parameter. Parameter is empty."
    if not re.fullmatch(azure_container_name_pattern, account_name):
        return "Error: account_name is not valid per Azure naming rules."
    return None


def throw_if_account_name_is_invalid(account_name: str) -> None:
    """
    Validates the storage_account_name name and raises an exception if invalid.
    :param account_name: The name of the storage_account_name to validate.
    :raises AlertMessageError: If the storage_account_name name is invalid.
    """
    error_message = _find_account_name_error(account_name)
    if error_message:
        raise AlertMessageError(message=error_message)


def throw_if_any_parameter_is_invalid(account_name: str, container_name: str, blob_name: str | None = None) -> None:
    """
    Validates required Azure Storage parameters.
    Raises AlertMessageError if any parameter is invalid.
    - account_name and container_name are required.
    - blob_name is optional and only validated if provided.
    """
    _, account_warning = validate_azure_storage_account_name(account_name)
    if account_warning:
        raise AlertMessageError(account_warning)
    _, container_warning = validate_azure_storage_container_name(container_name)
    if container_warning:
        raise AlertMessageError(container_warning)
    if blob_name is not None:
        _, blob_warning = validate_azure_storage_blob_name(blob_name)
        if blob_warning:
            raise AlertMessageError(blob_warning)
