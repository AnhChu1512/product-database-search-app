import sys
from pathlib import Path

from app.importer.database_importer import (
    import_excel_file_to_database,
)

from app.search.search_engine import (
    search_products,
    get_product_details,
)


def test_real_import(file_path):

    file_path = Path(
        file_path
    ).resolve()

    print("\n")
    print("=" * 70)
    print("REAL EXCEL → DATABASE TEST")
    print("=" * 70)

    print(
        f"\nSource file:\n"
        f"{file_path}"
    )

    # ==================================================
    # IMPORT
    # ==================================================

    summary = (
        import_excel_file_to_database(
            file_path
        )
    )

    print("\n")
    print("=" * 70)
    print("IMPORT SUMMARY")
    print("=" * 70)

    print(
        f"Tables found:        "
        f"{summary['tables_found']}"
    )

    print(
        f"Rows processed:      "
        f"{summary['rows_processed']}"
    )

    print(
        f"Resolved imported:   "
        f"{summary['resolved_imported']}"
    )

    print(
        f"Unresolved imported: "
        f"{summary['unresolved_imported']}"
    )

    print(
        f"Invalid skipped:     "
        f"{summary['invalid_skipped']}"
    )

    print(
        f"Warnings:            "
        f"{summary['warnings']}"
    )

    # ==================================================
    # UNKNOWN COLUMNS
    # ==================================================

    print("\n")
    print("=" * 70)
    print("UNKNOWN COLUMNS")
    print("=" * 70)

    for sheet_name, columns in (
        summary[
            "unknown_columns"
        ].items()
    ):

        print(
            f"\nSheet: {sheet_name}"
        )

        if not columns:

            print("  None")

        else:

            for column in columns:

                print(
                    f"  ? {column}"
                )

    # ==================================================
    # SEARCH TEST
    # ==================================================

    sample_code = summary[
        "sample_product_code"
    ]

    if not sample_code:

        print(
            "\nNo resolved product was "
            "available for search testing."
        )

        return

    print("\n")
    print("=" * 70)
    print("SEARCH TEST")
    print("=" * 70)

    print(
        f"\nSearching for imported code: "
        f"{sample_code}"
    )

    search_results = search_products(
        sample_code
    )

    if not search_results:

        print(
            "ERROR: Imported product "
            "could not be found."
        )

        return

    print(
        f"\nProducts found: "
        f"{len(search_results)}"
    )

    for result in search_results:

        print(result)

    # ==================================================
    # FULL PRODUCT DETAILS
    # ==================================================

    product_id = search_results[0][
        "product_id"
    ]

    details = get_product_details(
        product_id
    )

    print("\n")
    print("=" * 70)
    print("PRODUCT DETAILS")
    print("=" * 70)

    for row in details:

        print("\n" + "-" * 60)

        print(
            f"Code:        "
            f"{row['product_code']}"
        )

        print(
            f"Name:        "
            f"{row['name']}"
        )

        print(
            f"Description: "
            f"{row['description']}"
        )

        print(
            f"Price:       "
            f"{row['price']} "
            f"{row['currency']}"
        )

        print(
            f"Origin:      "
            f"{row['origin']}"
        )

        print(
            f"Source:      "
            f"{row['file_name']}"
        )

        print(
            f"Sheet:       "
            f"{row['sheet_name']}"
        )

        print(
            f"Excel row:   "
            f"{row['row_number']}"
        )


if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "\nUsage:"
        )

        print(
            "python -m tests.test_real_import "
            "\"PATH_TO_FILE.xlsx\""
        )

        sys.exit(1)

    test_real_import(
        sys.argv[1]
    )