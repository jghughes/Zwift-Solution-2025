import re
from pathlib import Path
from urllib.parse import urlparse


def validate_url_format(url: str) -> tuple[bool, str]:
    """
    Returns (True, message) if url is valid, (False, error message) if not.
    Only checks format, not existence or reachability.
    """
    try:
        if not url:
            return False, "URL is empty or not a string."
        pattern = r"^https?://[^\s/$.?#].[^\s]*$"
        if re.match(pattern, url):
            return True, "URL format is valid."
        else:
            return False, f"URL format is invalid: {url}"
    except Exception as e:
        return False, f"Exception during URL validation: {e}"


def extract_filename_from_url(url: str) -> str:
    """
    Given a URL, returns the file name only.
    Example:
      url = "https://data.zsunr.com/riders/json/zwift/1193.json"
      returns "1193.json"
    """
    parsed = urlparse(url)
    path = parsed.path.lstrip("/")
    file = Path(path).name
    return file
