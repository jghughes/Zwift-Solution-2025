import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from pathlib import Path

from application_exceptions import AlertMessageError, AppTimeoutError, NetworkError
from azure_blob_storage_accessor import AzureBlobStorageAccessor
from azure_blob_storage_name_validation import throw_if_any_parameter_is_invalid
from internet_connectivity import warn_if_internet_not_connected
from repository_of_azure_storage_connection_strings import RepositoryOfAzureStorageConnectionStrings

_METHOD_FAILED_MESSAGE = "Method failed to complete."
_CALL_TIMED_OUT_MESSAGE = "Call timed out. Please try again later."


def _make_wait_time_message(start_timestamp: datetime) -> str:
    """
    Returns a message describing the wait time since start_timestamp.
    start_timestamp must be timezone-aware, e.g. datetime.now(UTC).
    """
    elapsed_seconds = (datetime.now(UTC) - start_timestamp).total_seconds()
    return f"Wait time was {elapsed_seconds:.1f} seconds."


class AzureBlobStorageServiceClient:
    """
    Thin service layer over AzureBlobStorageAccessor. Each public method validates its arguments, resolves the
    connection string for the named storage account, and invokes the accessor under a timeout.

    Error contract (applies to every method that calls the accessor):
      - AlertMessageError is raised for invalid arguments, for a storage account whose connection string
            cannot be found, and when a call times out or fails with a NetworkError while the machine is offline
            ("no internet connection"). Validation happens before any network call, so AppValidationError is seen
            only for a wrongly typed upload argument, because arguments are otherwise validated first.
      - AppTimeoutError is raised if the call exceeds timeout_seconds and the machine is online. The timeout
            covers the whole operation, including every page of a listing and the full transfer of an upload or
            download. Cancelling on timeout means the outcome of an upload or delete is then unknown.
      - Valid credentials without permission for the operation arrive as NetworkError with
            http_status 403, not AuthenticationError. See AzureBlobStorageAccessor.
      - Everything else raised by the accessor (AuthenticationError, NetworkError, NotFoundError,
            AlreadyExistsError, AppValidationError, AppErrorBase) propagates unchanged, with its details intact.
            See the accessor's docstrings for exactly when each is raised.

    Argument rules (stricter than Azure's own):
      - storage_account_name: 3 to 24 lowercase letters or digits.
      - container_name: valid per Azure container naming rules.
      - blob_name: 1 to 1024 characters, must have a file extension, and must not contain \\ ? # or %.
            Spaces are allowed. A blob that already exists in Azure under a name breaking these rules cannot be
            addressed (read, checked or deleted) through this client.
    """

    def __init__(self, connection_strings_filepath: Path, timeout_seconds: float = 30):
        """
        connection_strings_filepath is the text file holding the Azure storage account connection strings,
        one per line. The caller owns its location so that this library stays application-neutral.
        """
        self.__storage_gateway = AzureBlobStorageAccessor()
        self.__connection_string_repository = RepositoryOfAzureStorageConnectionStrings(connection_strings_filepath)
        self.__timeout_seconds = timeout_seconds

    async def _execute_async[T](
        self,
        storage_account_name: str,
        container_name: str,
        blob_name: str | None,
        operation: Callable[[str], Awaitable[T]],
    ) -> T:
        """
        Shared pipeline for every public method: validate, resolve the connection string, then await the
        accessor call under the timeout. blob_name is validated only if provided. Connectivity is not checked
        up front; it is diagnosed only after a timeout or NetworkError, to report an offline machine accurately.
        """
        start = datetime.now(UTC)
        throw_if_any_parameter_is_invalid(storage_account_name, container_name, blob_name)
        storage_account_connection_string = (
            self.__connection_string_repository.get_azure_storage_account_connection_string(storage_account_name)
        )
        try:
            return await asyncio.wait_for(operation(storage_account_connection_string), timeout=self.__timeout_seconds)
        except TimeoutError as ex:
            await self.__throw_if_offline_async(ex)
            raise AppTimeoutError(
                message=f"{_METHOD_FAILED_MESSAGE} {_CALL_TIMED_OUT_MESSAGE} {_make_wait_time_message(start)}",
                timeout_seconds=self.__timeout_seconds,
                inner_exception=ex,
            ) from ex
        except NetworkError as ex:
            await self.__throw_if_offline_async(ex)
            raise

    @staticmethod
    async def __throw_if_offline_async(cause: Exception) -> None:
        # The check does blocking socket I/O, so keep it off the event loop.
        warning = await asyncio.to_thread(warn_if_internet_not_connected)
        if warning:
            raise AlertMessageError(warning) from cause

    async def get_if_service_is_answering_async(self) -> bool:
        """Not applicable for this client, which uses no external service. Always returns True."""
        return True

    async def get_service_endpoints_info_async(self) -> list[str]:
        """Not applicable for this client, which uses no external service. Always returns an empty list."""
        return []

    async def get_if_container_exists_async(self, storage_account_name: str, container_name: str) -> bool:
        """
        Returns True if the container exists, False if it does not. A missing container is a normal answer, not an
        error, so NotFoundError is never raised.

        Raises AlertMessageError if storage_account_name or container_name is invalid, if no connection string
        is found for the account, or if the call fails with a NetworkError or times out while the machine is
        offline. AppTimeoutError is raised if the call times out while online. Failures reported by the accessor,
        such as AuthenticationError or NetworkError, propagate unchanged.
        """
        return await self._execute_async(
            storage_account_name,
            container_name,
            None,
            lambda storage_account_connection_string: self.__storage_gateway.get_if_container_exists_async(
                storage_account_connection_string, container_name
            ),
        )

    async def get_particulars_of_blobs_in_container_async(
        self,
        storage_account_name: str,
        container_name: str,
        name_starts_with: str | None = None,
        name_contains: list[str] | None = None,
    ) -> dict[str, int]:
        """
        Returns a dict of blob name to size in bytes for the blobs in the container, in lexicographic order of
        blob name. The dict is empty if no blob matches the filters, which is a normal answer, not an error.

        Filters (both are case-sensitive, and when both are given a blob must satisfy both):

        name_starts_with  -- SERVER-SIDE filter. Only blobs whose full name, including any virtual folder path,
                                                 starts with this literal prefix are transferred from Azure. Prefer it whenever the
                                                 leading part of the name is known (e.g. "2026/10/"), because it is far cheaper on
                                                 large containers. None, "" and "*" all mean "no prefix filter". "*" is not a
                                                 wildcard and not a literal asterisk.

        name_contains     -- CLIENT-SIDE filter, a list of substrings OR-ed together: a blob is kept if its name
                                                 contains any item. Azure cannot search for a substring, so every blob that survives
                                                 name_starts_with is fetched and then tested. Combine it with name_starts_with to
                                                 reduce the number of blobs fetched. None or an empty list means "no substring
                                                 filter". Items that are "", "*" or None are ignored. Any other item is a literal
                                                 substring matched anywhere in the full blob name.

        Calling with no filters lists the whole container, which can be slow and memory-hungry for a large one,
        and must complete within the client's timeout.

        Raises AlertMessageError if storage_account_name or container_name is invalid, if no connection string
        is found for the account, or if the call fails with a NetworkError or times out while the machine is
        offline. AppTimeoutError is raised if the call times out while online. Failures reported by the accessor,
        such as NotFoundError (the container does not exist), AuthenticationError or NetworkError, propagate
        unchanged.
        """
        list_of_blob_properties = await self._execute_async(
            storage_account_name,
            container_name,
            None,
            lambda storage_account_connection_string: self.__storage_gateway.list_blobs_in_container_async(
                storage_account_connection_string,
                container_name,
                name_starts_with=name_starts_with,
                name_contains=name_contains,
            ),
        )
        return {blob.name: blob.size for blob in list_of_blob_properties}

    async def get_if_blob_exists_async(self, storage_account_name: str, container_name: str, blob_name: str) -> bool:
        """
        Returns True if the blob exists, False if it does not. A missing blob is a normal answer, not an error.
        False is also returned if the container itself does not exist, because Azure reports both as "not found".
        NotFoundError is therefore never raised.

        Raises AlertMessageError if storage_account_name, container_name or blob_name is invalid (blob_name must
        have a file extension and must not contain \\ ? # or %), if no connection string is found for the account,
        or if the call fails with a NetworkError or times out while the machine is offline. AppTimeoutError is
        raised if the call times out while online. Failures reported by the accessor, such as AuthenticationError
        or NetworkError, propagate unchanged.
        """
        return await self._execute_async(
            storage_account_name,
            container_name,
            blob_name,
            lambda storage_account_connection_string: self.__storage_gateway.get_if_blob_exists_async(
                storage_account_connection_string, container_name, blob_name
            ),
        )

    async def get_absolute_uri_of_blob_async(
        self, storage_account_name: str, container_name: str, blob_name: str
    ) -> str | None:
        """
        Returns the blob's absolute URL, or None if the blob does not exist. None is also returned if the
        container itself does not exist, because Azure reports both as "not found". A missing blob is a normal
        answer, not an error, so NotFoundError is never raised. The URL means "the blob existed a moment ago",
        not a guarantee that it still exists.

        The URL is percent-encoded, so a blob named "my file.txt" is returned as ".../my%20file.txt". This is the
        valid form and can be used directly in an HTTP request. Do not pass it back in as a blob_name (this
        client rejects any name containing %). Use urllib.parse.unquote only for display.

        The URL carries no credentials if the connection string uses an account key, so the caller can open it
        only if the blob is publicly readable. If the connection string uses a SAS token, the token is appended
        to the URL as a query string. The URL is then a live credential and must not be logged, displayed or
        shared more widely than the token's permissions and expiry justify.

        Raises AlertMessageError if storage_account_name, container_name or blob_name is invalid (blob_name must
        have a file extension and must not contain \\ ? # or %), if no connection string is found for the account,
        or if the call fails with a NetworkError or times out while the machine is offline. AppTimeoutError is
        raised if the call times out while online. Failures reported by the accessor, such as AuthenticationError
        or NetworkError, propagate unchanged.
        """
        return await self._execute_async(
            storage_account_name,
            container_name,
            blob_name,
            lambda storage_account_connection_string: self.__storage_gateway.get_absolute_uri_of_blob_async(
                storage_account_connection_string, container_name, blob_name
            ),
        )

    async def delete_block_blob_if_exists_async(
        self, storage_account_name: str, container_name: str, blob_name: str
    ) -> bool:
        """
        Returns True if the blob (and its snapshots) was deleted, False if it did not exist. A missing blob is a
        normal outcome, so this method is idempotent. False is also returned if the container itself does not
        exist, because Azure reports both as "not found", so the caller cannot distinguish the two cases.
        NotFoundError is therefore never raised.

        Raises AlertMessageError if storage_account_name, container_name or blob_name is invalid (blob_name must
        have a file extension and must not contain \\ ? # or %), if no connection string is found for the account,
        or if the call fails with a NetworkError or times out while the machine is offline. AppTimeoutError is
        raised if the call times out while online. Failures reported by the accessor propagate unchanged:
        AuthenticationError if the credentials themselves are rejected, and NetworkError if the service is
        unreachable or returns an unexpected HTTP error. Note that valid credentials without permission to
        delete (for example a SAS token lacking the delete permission) are reported as NetworkError with
        http_status 403, not AuthenticationError.

        If the call times out, whether the blob was deleted is unknown. Deletion is idempotent, so the caller
        can safely retry.
        """
        return await self._execute_async(
            storage_account_name,
            container_name,
            blob_name,
            lambda storage_account_connection_string: self.__storage_gateway.delete_blob_if_exists_async(
                storage_account_connection_string, container_name, blob_name
            ),
        )

    async def upload_bytes_to_block_blob_async(
        self,
        storage_account_name: str,
        container_name: str,
        blob_name: str,
        bytes_to_upload: bytes,
        overwrite: bool = False,
        create_container_if_not_exist: bool = False,
    ) -> str:
        """Uploads (overwriting) and returns the url of the blob."""
        if not bytes_to_upload:
            raise AlertMessageError("Error: bytes_to_upload must be non-empty bytes or bytearray.")
        return await self._execute_async(
            storage_account_name,
            container_name,
            blob_name,
            lambda storage_account_connection_string: self.__storage_gateway.upload_bytes_async(
                storage_account_connection_string,
                container_name,
                blob_name,
                bytes_to_upload,
                overwrite=overwrite,
                create_container_if_not_exist=create_container_if_not_exist,
            ),
        )

    async def upload_string_to_block_blob_async(
        self,
        storage_account_name: str,
        container_name: str,
        blob_name: str,
        string_to_upload: str,
        overwrite: bool = False,
        create_container_if_not_exist: bool = False,
    ) -> str:
        """
        Uploads the string, UTF-8 encoded, as a block blob and returns the blob's absolute URL. Overwrites an
        existing blob with the same name without warning, so AlreadyExistsError is never raised for the blob.
        The content type is inferred from the blob name's extension. If create_container_if_not_exist is True,
        a missing container is created first, and a container that already exists is not an error.

        The returned URL is percent-encoded, so a blob named "my file.txt" is returned as ".../my%20file.txt".
        This is the valid form for an HTTP request. Do not pass it back in as a blob_name (this client rejects
        any name containing %). It carries no credentials with an account-key connection string, but includes
        the SAS token as a query string if the connection string uses one, in which case treat the URL as a
        secret.

        Raises AlertMessageError if string_to_upload is empty (this client refuses to upload zero-length blobs,
        although the accessor itself allows them), if storage_account_name, container_name or blob_name is
        invalid (blob_name must have a file extension and must not contain \\ ? # or %), if no connection string
        is found for the account, or if the call fails with a NetworkError or times out while the machine is
        offline. AppTimeoutError is raised if the call times out while online. Failures reported by the accessor
        propagate unchanged: AppValidationError if string_to_upload is not a str; NotFoundError if the container
        does not exist and create_container_if_not_exist is False; AuthenticationError if the credentials
        themselves are rejected; AlreadyExistsError only if the container must be created but a conflicting
        operation blocks it, such as the container still being deleted, in which case the caller should wait
        and retry; and NetworkError if the service is unreachable or returns an unexpected HTTP error. Valid
        credentials without permission to write (for example a SAS token lacking the write or create
        permission) are reported as NetworkError with http_status 403, not AuthenticationError.

        The timeout covers the whole transfer, so a large upload on a slow link can exceed the default 30
        seconds. If the call times out or fails, the caller should not assume the blob was left unchanged.
        Uploading is idempotent, so the caller can safely retry.
        """
        if not string_to_upload:
            raise AlertMessageError("Error: string_to_upload must be a non-empty string.")
        return await self._execute_async(
            storage_account_name,
            container_name,
            blob_name,
            lambda storage_account_connection_string: self.__storage_gateway.upload_string_async(
                storage_account_connection_string,
                container_name,
                blob_name,
                string_to_upload,
                overwrite=overwrite,
                create_container_if_not_exist=create_container_if_not_exist,
            ),
        )

    async def download_block_blob_as_bytes_async(
        self, storage_account_name: str, container_name: str, blob_name: str
    ) -> bytes:
        """
        Returns the blob's full contents as bytes, read entirely into memory. This is unsuitable for very large
        blobs. An empty blob returns b"". Unlike get_if_blob_exists_async, a missing blob is an error, not a
        normal answer.

        Raises AlertMessageError if storage_account_name, container_name or blob_name is invalid (blob_name must
        have a file extension and must not contain \\ ? # or %), if no connection string is found for the account,
        or if the call fails with a NetworkError or times out while the machine is offline. AppTimeoutError is
        raised if the call times out while online. Failures reported by the accessor propagate unchanged:
        NotFoundError if the blob does not exist, or if the container does not exist, because Azure reports both
        as "not found" and the caller cannot distinguish them; AuthenticationError if the credentials themselves
        are rejected; and NetworkError if the service is unreachable or returns an unexpected HTTP error. Valid
        credentials without permission to read (for example a SAS token lacking the read permission) are
        reported as NetworkError with http_status 403, not AuthenticationError.

        The timeout covers the whole transfer, so a large blob on a slow link can exceed the default 30 seconds.
        A failure part-way through the transfer is raised, never returned as truncated data. Downloading is
        read-only, so the caller can safely retry.
        """
        return await self._execute_async(
            storage_account_name,
            container_name,
            blob_name,
            lambda storage_account_connection_string: self.__storage_gateway.download_async(
                storage_account_connection_string, container_name, blob_name
            ),
        )
