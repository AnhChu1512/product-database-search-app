from app.importer.normalizer import (
    normalize_text,
    normalize_product_code,
    normalize_price,
    normalize_currency,
    normalize_origin,
    normalize_row,
)

from app.importer.row_validator import (
    validate_row,
)


def test_individual_values():

    print("\nTEXT")
    print("=" * 60)

    print(
        normalize_text(
            "  Carbon   steel\npipe  "
        )
    )

    print(
        normalize_text("N/A")
    )

    print("\nPRODUCT CODE")
    print("=" * 60)

    print(
        normalize_product_code(
            7430050209
        )
    )

    print(
        normalize_product_code(
            7430050209.0
        )
    )

    print("\nPRICE")
    print("=" * 60)

    prices = [
        1250,
        1250.50,
        "1,250.50",
        "1.250,50",
        "988.605",
        "5.931.630",
        "1250,50",
        "N/A",
    ]

    for value in prices:

        print(
            f"{repr(value):15} "
            f"-> "
            f"{normalize_price(value)}"
        )

    print("\nCURRENCY")
    print("=" * 60)

    currencies = [
        "EUR",
        "eur",
        "€",
        "USD",
        "$",
        "VND",
        "N/A",
    ]

    for value in currencies:

        print(
            f"{repr(value):10} "
            f"-> "
            f"{normalize_currency(value)}"
        )


def test_rows():

    print("\n")
    print("=" * 60)
    print("ROW VALIDATION")
    print("=" * 60)

    test_rows = [

        # Normal resolved product
        {
            "product_code": "ABC123",
            "name": "Widget X",
            "description": "Industrial widget",
            "price": "988.605",
            "currency": "EUR",
            "origin": "Germany",
            "_excel_row": 3,
        },

        # No code, but useful description
        {
            "product_code": None,
            "name": None,
            "description": "Carbon steel pipe",
            "price": "1250",
            "currency": "EUR",
            "origin": "Germany",
            "_excel_row": 4,
        },

        # Useless row
        {
            "product_code": None,
            "name": None,
            "description": None,
            "price": "500",
            "currency": "EUR",
            "origin": None,
            "_excel_row": 5,
        },
    ]

    for raw_row in test_rows:

        normalized = normalize_row(
            raw_row
        )

        validation = validate_row(
            normalized
        )

        print("\nRaw:")
        print(raw_row)

        print("\nNormalized:")
        print(normalized)

        print("\nValidation:")
        print(validation)

        print("-" * 60)


if __name__ == "__main__":

    test_individual_values()
    test_rows()