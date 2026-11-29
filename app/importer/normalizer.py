import re
import math
import unicodedata
import pandas as pd

def normalize_header(value):
    """
    Convert an Excel column header into a standardized
    string used for alias matching.

    Examples:

        "Product Code"
        " PRODUCT CODE "
        "Product\\nCode"

    all become:

        "product code"
    """

    if value is None:
        return ""

    value = str(value)

    value = unicodedata.normalize(
        "NFKC",
        value
    )

    value = (
        value
        .replace("\u200b", "")
        .replace("\u200c", "")
        .replace("\u200d", "")
        .replace("\ufeff", "")
    )

    # Replace line breaks and tabs with spaces.
    value = value.replace("\n", " ")
    value = value.replace("\r", " ")
    value = value.replace("\t", " ")

    # Convert to lowercase.
    value = value.lower()

    # Collapse repeated whitespace.
    value = re.sub(r"\s+", " ", value)

    # Remove whitespace around the text.
    value = value.strip()

    return value

from app.importer.format_config import load_field_config


def build_alias_lookup():
    """
    Create a dictionary that maps normalized Excel
    headers to internal field names.

    Example:

        "item code" -> "product_code"
        "unit price" -> "price"
    """

    config = load_field_config()

    lookup = {}

    for internal_field, settings in config.items():

        aliases = settings.get("aliases", [])

        for alias in aliases:

            normalized_alias = normalize_header(alias)

            if normalized_alias in lookup:
                raise ValueError(
                    f"Duplicate alias detected: "
                    f"'{normalized_alias}'"
                )

            lookup[normalized_alias] = internal_field

    return lookup

def map_header(header):
    """
    Map one Excel column header to an internal field.

    Returns None if the column is not recognized.
    """

    lookup = build_alias_lookup()

    normalized = normalize_header(header)

    return lookup.get(normalized)

def map_headers(headers):
    """
    Map a list of Excel column headers into
    normalized internal fields.

    Returns:
        mapped_columns
        unknown_columns
    """

    mapped_columns = {}
    unknown_columns = []

    for header in headers:

        internal_field = map_header(header)

        if internal_field is None:

            unknown_columns.append(header)

        else:

            mapped_columns[header] = internal_field

    return mapped_columns, unknown_columns

from app.importer.format_config import get_required_fields

MISSING_VALUES = {
    "",
    "n/a",
    "na",
    "n.a.",
    "none",
    "null",
    "-",
    "--",
}


def is_missing(value):
    """
    Return True when a value should be treated as missing.
    """

    if value is None:
        return True

    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass

    if isinstance(value, str):
        return value.strip().lower() in MISSING_VALUES

    return False


def validate_mapped_fields(mapped_columns):
    """
    Check whether all required internal fields
    were detected.
    """

    required_fields = set(
        get_required_fields()
    )

    detected_fields = set(
        mapped_columns.values()
    )

    missing_fields = (
        required_fields - detected_fields
    )

    return sorted(missing_fields)

if __name__ == "__main__":

    headers = [
        
        "Product Name",
        "Product Description",
        "Unit Price",
        "Currency",
        "Made In",
        "Supplier Notes",
        "Internal Comment"
    ]

    mapped, unknown = map_headers(headers)

    print("\nMapped columns:")

    for original, internal in mapped.items():

        print(
            f"{original} -> {internal}"
        )

    print("\nUnknown columns:")

    for column in unknown:

        print(column)

    missing = validate_mapped_fields(mapped)

    print("\nMissing required fields:")

    if missing:

        for field in missing:
            print(field)

    else:

        print("None")

def normalize_text(value):
    """
    Clean general text while preserving its meaning.
    """

    if is_missing(value):
        return None

    value = str(value)

    value = value.replace("\r", " ")
    value = value.replace("\n", " ")
    value = value.replace("\t", " ")

    value = re.sub(r"\s+", " ", value)

    value = value.strip()

    return value or None

def normalize_product_code(value):
    """
    Convert a product code into a clean string.

    Product codes are stored as text even when Excel
    represents them numerically.
    """

    if is_missing(value):
        return None

    # Excel may return an integer-looking code as float,
    # for example 7430050209.0.
    if isinstance(value, float):

        if math.isfinite(value) and value.is_integer():
            return str(int(value))

    value = str(value).strip()

    # Handle strings like "12345.0"
    if re.fullmatch(r"\d+\.0", value):
        value = value[:-2]

    return value or None

CURRENCY_ALIASES = {
    "€": "EUR",
    "eur": "EUR",
    "euro": "EUR",

    "$": "USD",
    "usd": "USD",
    "us dollar": "USD",

    "£": "GBP",
    "gbp": "GBP",

    "vnd": "VND",
    "vnđ": "VND",
    "đ": "VND",
}

def normalize_part_number(value):
    """
    Normalize part numbers while preserving them
    as identifiers/text.

    Examples:
        12345      -> "12345"
        12345.0    -> "12345"
        "AB-123"   -> "AB-123"
        "001234"   -> "001234"
    """

    if is_missing(value):
        return None

    if isinstance(value, float):

        if value.is_integer():
            return str(
                int(value)
            )

    text = normalize_text(
        value
    )

    if text is None:
        return None

    # Excel sometimes turns numeric identifiers
    # into text such as "12345.0".
    if re.fullmatch(
        r"\d+\.0",
        text
    ):

        return text[:-2]

    return text

def normalize_currency(value):
    """
    Normalize common currency names/symbols to ISO-style codes.
    """

    if is_missing(value):
        return None

    text = normalize_text(value)

    if text is None:
        return None

    normalized = CURRENCY_ALIASES.get(
        text.lower()
    )

    if normalized:
        return normalized

    # Preserve unknown currency codes instead of deleting them.
    return text.upper()

def normalize_origin(value):
    """
    Clean origin text without trying to standardize
    country names yet.
    """

    return normalize_text(value)

def normalize_price(value):
    """
    Convert common Excel/string price formats to float.

    Examples:
        1250
        1250.50
        "1,250.50"
        "1.250,50"
        "988.605"
        "5.931.630"

    Returns None if the value cannot be interpreted safely.
    """

    if is_missing(value):
        return None

    # Already numeric
    if isinstance(value, (int, float)):

        if isinstance(value, float) and not math.isfinite(value):
            return None

        return float(value)

    text = normalize_text(value)

    if text is None:
        return None

    # Remove common currency characters and spaces.
    text = (
        text
        .replace("€", "")
        .replace("$", "")
        .replace("£", "")
        .replace("₫", "")
        .replace(" ", "")
    )

    # Keep only digits, separators and minus sign.
    text = re.sub(
        r"[^0-9,.\-]",
        "",
        text
    )

    if not text:
        return None

    comma_count = text.count(",")
    dot_count = text.count(".")

    # --------------------------------------------------
    # BOTH "." AND ","
    # Last separator is assumed to be decimal separator.
    #
    # 1,250.50 -> 1250.50
    # 1.250,50 -> 1250.50
    # --------------------------------------------------

    if comma_count and dot_count:

        if text.rfind(".") > text.rfind(","):

            text = text.replace(",", "")

        else:

            text = text.replace(".", "")
            text = text.replace(",", ".")

    # --------------------------------------------------
    # ONLY DOTS
    # --------------------------------------------------

    elif dot_count:

        parts = text.split(".")

        # 5.931.630
        if (
            len(parts) > 2
            and all(
                len(part) == 3
                for part in parts[1:]
            )
        ):
            text = "".join(parts)

        # 988.605
        elif (
            len(parts) == 2
            and len(parts[1]) == 3
        ):
            # MVP assumption:
            # one separator followed by exactly 3 digits
            # is treated as thousands separator.
            text = "".join(parts)

    # --------------------------------------------------
    # ONLY COMMAS
    # --------------------------------------------------

    elif comma_count:

        parts = text.split(",")

        # 5,931,630
        if (
            len(parts) > 2
            and all(
                len(part) == 3
                for part in parts[1:]
            )
        ):
            text = "".join(parts)

        # 988,605
        elif (
            len(parts) == 2
            and len(parts[1]) == 3
        ):
            text = "".join(parts)

        # 1250,50
        else:
            text = text.replace(",", ".")

    try:
        return float(text)

    except ValueError:
        return None

def normalize_row(row):
    """
    Normalize one imported Excel row into the
    application's internal field structure.
    """

    return {
        "product_code": normalize_product_code(
            row.get("product_code")
        ),

        "name": normalize_text(
            row.get("name")
        ),

        "description": normalize_text(
            row.get("description")
        ),

        "part_number": normalize_part_number(
            row.get("part_number")
        ),

        "oem": normalize_text(
            row.get("oem")
        ),

        "unit": normalize_text(
            row.get("unit")
        ),

        "supplier": normalize_text(
            row.get("supplier")
        ),

        "price": normalize_price(
            row.get("price")
        ),

        "currency": normalize_currency(
            row.get("currency")
        ),

        "origin": normalize_text(
            row.get("origin")
        ),

        "_excel_row": row.get(
            "_excel_row"
        ),
    }