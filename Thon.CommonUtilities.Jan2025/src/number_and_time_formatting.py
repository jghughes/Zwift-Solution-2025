from datetime import UTC, datetime
from decimal import ROUND_DOWN, Decimal


def truncate(f: float, n: int) -> float:
    # Decimal on the shortest repr avoids binary float noise: int(0.29 * 100) is 28, not 29
    return float(Decimal(repr(float(f))).quantize(Decimal(1).scaleb(-n), rounding=ROUND_DOWN))


def round_to_nearest_10(x: float) -> int:
    """
    Round an int or float to the nearest multiple of 10.

    Args:
        x (int or float): The number to round.

    Returns:
        int: The rounded value, e.g., 23 -> 20, 25 -> 30, 30 -> 30.
    """
    return int(round(x / 10.0) * 10)


def format_number_1dp(x: float) -> str:
    """
    Format a float to one decimal place, always showing the decimal digit (including trailing zero).

    Args:
        x (float): The number to format.

    Returns:
        str: The formatted string, e.g., '12.0', '3.5', '0.0'.
    """
    return f"{x:.1f}"


def format_number_2dp(x: float) -> str:
    """
    Format a float to two decimal places, always showing the decimal digit (including trailing zero).

    Args:
        x (float): The number to format.

    Returns:
        str: The formatted string, e.g., '12.00', '3.56', '0.01'.
    """
    return f"{x:.2f}"


def format_number_3dp(x: float) -> str:
    """
    Format a float to two decimal places, always showing the decimal digit (including trailing zero).

    Args:
        x (float): The number to format.

    Returns:
        str: The formatted string, e.g., '12.00', '3.56', '0.01'.
    """
    return f"{x:.3f}"


def format_number_4dp(x: float) -> str:
    """
    Format a float to two decimal places, always showing the decimal digit (including trailing zero).

    Args:
        x (float): The number to format.

    Returns:
        str: The formatted string, e.g., '12.0000', '3.5600', '0.0100'.
    """
    return f"{x:.4f}"


def format_number_2sig(x: int | float) -> str:
    """
    Format a number in compact scientific or fixed-point notation with 2 significant digits.

    Args:
        x (int or float): The number to format.

    Returns:
        str: The formatted string, e.g., '1.2e+03' or '12'.
    """
    return f"{x:.2g}"


def format_number_4sig(x: int | float) -> str:
    """
    Format a number in compact scientific or fixed-point notation with 4 significant digits.

    Args:
        x (int or float): The number to format.

    Returns:
        str: The formatted string, e.g., '1.234e+03' or '1234'.
    """
    return f"{x:.4g}"


def format_number_with_comma_separators(x: int | float) -> str:
    """
    Format a number with thousands separators and up to 2 decimal places.
    For floats, trailing zeros and decimal points are removed if unnecessary.

    Args:
        x (int or float): The number to format.

    Returns:
        str: The formatted string, e.g., '1,234' or '1,234.56'.
    """
    if isinstance(x, int):
        return f"{x:,}"
    else:
        return f"{x:,.2f}".rstrip("0").rstrip(".") if "." in f"{x:,.2f}" else f"{x:,.2f}"


def format_number_0dp_padded1(x: int | float) -> str:
    """
    Round a float to zero decimal places (nearest integer) and return a string
    padded with leading zeros so the result is at least 2 characters long.

    Examples:
        5.3   -> "5"
        1234.7-> "1235"
        -5.2  -> "-5"

    Note: If the rounded integer requires more than 1 character (e.g. 1),
    the full number will be returned (no truncation).
    """
    rounded = round(x)
    return f"{rounded:01d}"


def format_number_0dp_padded2(x: int | float) -> str:
    """
    Round a float to zero decimal places (nearest integer) and return a string
    padded with leading zeros so the result is at least 2 characters long.

    Examples:
        5.3   -> "05"
        1234.7-> "1235"
        -5.2  -> "-05"

    Note: If the rounded integer requires more than 2 characters (e.g. 12),
    the full number will be returned (no truncation).
    """
    rounded = round(x)
    return f"{rounded:02d}"


def format_number_0dp_padded3(x: int | float) -> str:
    """
    Round a float to zero decimal places (nearest integer) and return a string
    padded with leading zeros so the result is at least 3 characters long.

    Examples:
        5.3   -> "005"
        1234.7-> "12345"
        -5.2  -> "-005"

    Note: If the rounded integer requires more than 3 characters (e.g. 1234),
    the full number will be returned (no truncation).
    """
    rounded = round(x)
    return f"{rounded:03d}"


def format_number_0dp_padded4(x: int | float) -> str:
    """
    Round a float to zero decimal places (nearest integer) and return a string
    padded with leading zeros so the result is at least 4 characters long.

    Examples:
        5.3   -> "0005"
        1234.7-> "1235"
        -5.2  -> "-005"

    Note: If the rounded integer requires more than 4 characters (e.g. 12345),
    the full number will be returned (no truncation).
    """
    rounded = round(x)
    return f"{rounded:04d}"


def format_pretty_duration_hms(seconds: float) -> str:
    hours, remainder = divmod(seconds, 3600)
    minutes, remaining_seconds = divmod(remainder, 60)
    # Format seconds with one leading zero if < 10, else no leading zero
    remaining_seconds_text = f"{remaining_seconds:03.1f}" if remaining_seconds < 10 else f"{remaining_seconds:0.1f}"
    if hours >= 1:
        return f"{int(hours)} hours {int(minutes):02} minutes {remaining_seconds_text} seconds"
    elif minutes >= 1:
        return f"{int(minutes):02} minutes {remaining_seconds_text} seconds"
    else:
        return f"{remaining_seconds_text} seconds"


def format_timestamp_as_yyyy_mm_dd(ts: float | None = None) -> str:
    """
    Format a timestamp (seconds since epoch) as 'YYYY-MM-DD'.
    If no timestamp is provided, use the current time.

    Args:
        ts (float, optional): Unix timestamp. Defaults to None (current time).

    Returns:
        str: The formatted date string, e.g., '2025-08-15'.
    """
    # astimezone() converts to the machine's local zone, so the date is the local calendar date as before.
    dt = (datetime.fromtimestamp(ts, UTC) if ts is not None else datetime.now(UTC)).astimezone()
    return dt.strftime("%Y-%m-%d")


def get_current_utc_iso8601_timestamp() -> str:
    """
    Format the current UTC time as ISO 8601 string with 'Z' suffix.
    Returns:
        str: The formatted ISO 8601 string, e.g., '2025-08-15T12:34:56.789Z'.
    """
    dt = datetime.now(UTC)
    ms = int(dt.microsecond / 1000)
    return dt.strftime(f"%Y-%m-%dT%H:%M:%S.{ms:03d}Z")


def format_elapsed_seconds_for_display(elapsed_time: float) -> str:
    """
    Returns a human-readable string representing the elapsed time, e.g. "12.34 seconds", "1 min 2.0 sec"
    or "1 hr 2 min 3 sec". Uses seconds, minutes, or hours as appropriate (not a fixed hh:mm:ss layout).
    Assumes elapsed_time is in seconds.
    """
    if elapsed_time < 60:
        return f"{elapsed_time:.2f} seconds"
    elif elapsed_time < 3600:
        minutes = int(elapsed_time // 60)
        seconds = elapsed_time % 60
        return f"{minutes} min {seconds:.1f} sec"
    else:
        hours = int(elapsed_time // 3600)
        minutes = int((elapsed_time % 3600) // 60)
        seconds = elapsed_time % 60
        return f"{hours} hr {minutes} min {seconds:.0f} sec"


def format_byte_count_for_display(number_of_bytes: int) -> str:
    """
    Returns a human-readable string representing the size in bytes, KB, or MB.
    """
    if number_of_bytes < 1024:
        return f"{number_of_bytes} bytes"
    elif number_of_bytes < 1024 * 1024:
        kb = number_of_bytes / 1024
        return f"{kb:.1f} KB"
    else:
        mb = number_of_bytes / (1024 * 1024)
        return f"{mb:.2f} MB"
