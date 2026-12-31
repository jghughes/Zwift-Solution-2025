from pathlib import Path

from azure_blob_storage_service_client import AzureBlobStorageServiceClient
from storage_config import FILEPATH_AZURE_CONNECTION_STRINGS


async def upload_text_to_blob_storage_in_azure(
    storage_account_name: str,
    container_name: str,
    blob_name: str,
    text: str,
) -> str:
    """Uploads the text as a block blob, overwriting any existing blob, and returns the URL of the blob."""
    azure_client = AzureBlobStorageServiceClient(Path(FILEPATH_AZURE_CONNECTION_STRINGS))
    url_of_uploaded_blob = await azure_client.upload_string_to_block_blob_async(
        storage_account_name, container_name, blob_name, text, True, False
    )
    return url_of_uploaded_blob
