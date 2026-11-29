from app.importer.normalizer import is_missing

def validate_row(row):
    """
    Validate one normalized row.

    Returns:
        {
            "valid": True/False,
            "classification": "resolved" / "unresolved" / "ignored",
            "errors": [...],
            "warnings": [...]
        }
    """

    errors = []
    warnings = []

    product_code = row.get("product_code")
    name = row.get("name")
    description = row.get("description")
    price = row.get("price")

    part_number = row.get(
        "part_number"
    )

    # --------------------------------------------------
    # DETERMINE WHETHER IDENTIFYING VALUES EXIST
    # --------------------------------------------------

    has_product_code = not is_missing(product_code)
    has_name = not is_missing(name)
    has_description = not is_missing(description)
    has_part_number = not is_missing(
        part_number
    )

    # --------------------------------------------------
    # CLASSIFICATION
    # --------------------------------------------------

    if has_product_code:

        classification = "resolved"

    elif (
        has_name
        or has_description
        or has_part_number
    ):

        classification = "unresolved"

    else:

        classification = "ignored"

    # --------------------------------------------------
    # PRICE VALIDATION
    # --------------------------------------------------

    if not is_missing(price):

        if isinstance(price, (int, float)):

            if price < 0:
                errors.append(
                    "Price cannot be negative."
                )

        else:

            errors.append(
                f"Price is not numeric: {price!r}"
            )

    # --------------------------------------------------
    # FINAL RESULT
    # --------------------------------------------------

    valid = (
        classification != "ignored"
        and not errors
    )

    return {
        "valid": valid,
        "classification": classification,
        "errors": errors,
        "warnings": warnings,
    }