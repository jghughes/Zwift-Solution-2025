from text_helpers import sanitise_string


def make_short_displayname(old_name: str) -> str:
    """
    Cleans up a given name according to the following rules:
    1. Trim spaces from the old name and replace any contained commas or dots with spaces.
    2. If the old name has only one word, capitalize the first letter of the word.
    3. If the old name has more than one word, concatenate the first word (with the first letter capitalized)
        with the capitalized first letter of the second word.

    Args:
        old_name (str): The original name to be cleaned.

    Returns:
        str: The cleaned-up new name.
    """
    old_name = cleanup_name_string(old_name)

    # Step 1: Trim spaces and replace commas or dots with spaces
    old_name = old_name.strip().replace(",", " ").replace(".", " ")

    # Step 2: Split the name into words
    name_parts = old_name.split()

    # Step 3: Determine the new name
    if len(name_parts) == 1:
        # If the old name has only one word, capitalize the first letter
        new_name = name_parts[0][0].upper() + name_parts[0][1:]
    elif len(name_parts) > 1:
        # If the old name has more than one word, concatenate the first word
        # (with only the first letter capitalized) with the capitalized first letter of the second word
        new_name = name_parts[0][0].upper() + name_parts[0][1:] + " " + name_parts[1][0].upper()
    else:
        # Handle edge cases where the name might be empty
        new_name = "Unknown"

    return new_name


def cleanup_name_string(name_to_clean: str | None) -> str:
    """
    Sanitises a Zwift rider's name and strips the team and club tags that riders embed in their names
    (for example 'ZSUNR' or 'CC').
    """
    sanitized_value = sanitise_string(name_to_clean)

    try:
        # Remove specific unwanted characters - this is a kludge - who knows what others out there lurk
        unwanted_characters: list[str] = sorted(
            [
                "ZSUN",
                "ZSUNR",
                "ZSUNstruck",
                "JOINcc",
                "WCCZSUNR",
                "ZSunR",
                "ZSUNr",
                "ZSUNShine",
                "HERD LITTLE PENGUINS",
                "ZSUNRAtomic",
                "ZSUNR Betelgeuse",
                "ZSuNR",
                "(NCC)",
                "CC Solaris Racing pb Suncoast Vet",
                "Evo Renegades",
                "Red Dwarfs",
                "Harlow Tri Club",
                "ZSUNR Neptune",
                "ZNeptune",
                "USMES",
                "5W4T",
                "12 Weeks Postpartum",
                "TeamZF",
                "ZSUNR COWS",
                "zsunr",
                "CC",
                "coalition",
                "SISU",
                "ZSUNR Pegasus",
                "MTCCSA",
                "EVOLVE",
                "OTR",
                "Njinga CC",
                "NZBRO",
                "CrushPod",
                "AsselinOptimum",
                "wcc",
                "HERD",
                "DIRT",
                "COPZ",
                "BEAT",
                "Optimum",
                "USMeS",
                "RAD",
                "NZBRO",
                "Synergy",
                "Artemis RacingVCRCCPatapsco Bikes",
                "AGTB",
                "6AM",
                "BOB",
                "Polaris",
                "GXY",
                "DRAFT",
                "ZSUNR MERCURY",
                "ZSUNR Centaurus",
                "LGBTQzZLDRF4CTeamIncorrigible",
                "CarpeDiemRacing",
                "ZSUNR Pulsars",
                "Velocity",
                "TEAM VARLO",
                "TZR FB",
                "Sea Dragons",
                "ZsunR",
                "Velos",
                "HABFRRCLOWAT",
                "COALITION",
                "Zsunr",
                "Roadrunners",
                "ODZ",
                "SZUNR",
                " TFC",
                "USAC 550844",
                "RK Rhinos",
                "(ZSUNR)",
                "[ZSUNR]",
                "(ZSUN)",
                "[ZSUN]",
                "CC",
                "wwhensonYoutube",
            ],
            key=len,
            reverse=True,
        )

        for char in unwanted_characters:
            sanitized_value = sanitized_value.replace(char, "")

        return sanitise_string(sanitized_value)
    except Exception:
        return sanitized_value
