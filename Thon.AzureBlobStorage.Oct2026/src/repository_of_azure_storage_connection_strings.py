from pathlib import Path

from application_exceptions import AlertMessageError
from file_reading_and_writing import read_lines


class RepositoryOfAzureStorageConnectionStrings:
    """
    Repository for managing Azure Storage account connection strings.

    This class provides methods to retrieve the connection string for an Azure
    Storage account by account name. Connection strings are read from a text
    file whose location is supplied by the caller, so this library knows nothing
    about any particular application's folder layout. Each instance caches the
    file contents to avoid repeated file reads.

    For security reasons, a key assumption is that a text file is
    stored externally so that connection strings are not exposed on
    GitHub. This is a secure-enough way to manage connection strings in
    a development environment. In a production environment, this
    repository would obtain secrets from Azure where production
    connection strings are securely stored.

    Methods:
        get_azure_storage_account_connection_string(account_name: str)
            -> str: Returns the connection string for a specific Azure
            Storage account. Raises AlertMessageError if the
            account is not found.
    """

    def __init__(self, connection_strings_filepath: Path) -> None:
        self._connection_strings_filepath = connection_strings_filepath
        self._cache_of_connection_strings: list[str] = []

    def _read_connection_strings(self) -> list[str]:
        return read_lines(self._connection_strings_filepath.parent, self._connection_strings_filepath.name)

    def get_azure_storage_account_connection_string(self, account_name: str) -> str:
        """
        Retrieves the connection string for a specific Azure Storage account. You must
        copy these from the Azure portal and store them in a .txt file. Preferably, use
        the secondary keys.
        Args:
            account_name (str): The name of the Azure Storage account.
        Returns:
            str: The connection string for the specified account.
        Raises:
            AlertMessageError: If the account name is not found in the cached connection strings.
        """
        if not self._cache_of_connection_strings:
            self._cache_of_connection_strings = self._read_connection_strings()
        for conn_str in self._cache_of_connection_strings:
            if f"AccountName={account_name};" in conn_str:
                return conn_str
        raise AlertMessageError(f"Connection string for Azure account '{account_name}' not found.")
