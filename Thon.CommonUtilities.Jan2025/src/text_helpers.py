import re
import unicodedata

# ============================================================
# Basic String Utilities
# ============================================================


def capitalize_first_letter(text: str | None) -> str:
    """
    Returns the input string with the first letter capitalized.
    Handles None or empty string gracefully.
    """
    if not text:
        return ""
    return text[0].upper() + text[1:]


def first_n_chars(text: str | None, n: int) -> str:
    """
    Returns the first n characters of the input string.
    Handles cases where text is None or shorter than n characters.
    """
    if text is None:
        return ""
    return text[:n]


# ============================================================
# String Concatenation Helpers
# ============================================================


def concat(*array_of_texts: str) -> str:
    """
    Concatenates a variable length array of texts.
    Skips texts that are null or whitespace.
    """
    return concat_with_separator("", *array_of_texts)


def concat_with_separator(separator: str, *array_of_texts: str) -> str:
    """
    Concatenates a variable length array of texts with a separator.
    Skips texts that are null or whitespace.
    """
    list_of_texts = [text for text in array_of_texts if text]
    if not list_of_texts:
        return ""
    return separator.join(list_of_texts)


def concat_as_sentences(*array_of_texts: str) -> str:
    """
    Concatenates texts with a space between each.
    Skips texts that are null or whitespace.
    """
    return concat_with_separator(" ", *array_of_texts)


def concat_as_lines(*array_of_texts: str) -> str:
    """
    Concatenates texts with each on a new line.
    Skips texts that are null or whitespace.
    """
    return concat_with_separator("\n", *array_of_texts)


def concat_as_paragraphs(*array_of_texts: str) -> str:
    """
    Concatenates texts with a linespace between each.
    Skips texts that are null or whitespace.
    """
    return concat_with_separator("\n\n", *array_of_texts)


# ============================================================
# Sanitising
# ============================================================


def sanitise_string(value: str | None) -> str:
    """
    Sanitizes a string by removing invalid Unicode characters, unwanted symbols (e.g., emoji),
    reducing multiple spaces to a single space, and stripping leading and trailing whitespace.

    Args:
        value (str): The string to sanitize.

    Returns:
        str: The sanitized string.
    """
    if value is None:
        return ""
    try:
        # Remove invalid Unicode characters (e.g., ?)
        sanitized_value = value.replace("\ufffd", "")
        # Remove invalid surrogate pairs or other invalid characters
        sanitized_value = sanitized_value.encode("utf-8", errors="ignore").decode("utf-8")
        # Remove unwanted Unicode characters (e.g., emoji, symbols)
        sanitized_value = "".join(
            char
            for char in sanitized_value
            if unicodedata.category(char)[0]
            not in {"C", "S", "P", "M"}  # Remove control, symbol, punctuation, and mark characters
        )
        # Remove specific unwanted characters - this is a kludge - who knows what others out there lurk in European name fields
        unwanted_characters = ["\u0144", "\u1559", "\u21c0", "\u2038", "\u21bc", "\u2036", "\u1557"]

        for char in unwanted_characters:
            sanitized_value = sanitized_value.replace(char, "")
        # Reduce multiple spaces (including tabs and newlines) to a single space
        sanitized_value = re.sub(r"\s+", " ", sanitized_value)
        # Strip leading and trailing spaces
        return sanitized_value.strip()
    except Exception as e:
        raise ValueError(f"Error sanitizing string '{value}'. Details: {e}") from e
