import sys
from pathlib import Path

from app.importer.excel_reader import (
    read_excel_file,
    split_resolved_and_unresolved,
)


def test_excel_file(file_path):

    file_path = Path(file_path)

    print("\n")
    print("=" * 70)
    print("EXCEL IMPORT TEST")
    print("=" * 70)

    print(f"\nFile:")
    print(file_path)

    results = read_excel_file(
        file_path
    )

    if not results:

        print(
            "\nNo recognizable product "
            "tables were found."
        )

        return

    print(
        f"\nRecognized tables: "
        f"{len(results)}"
    )

    for table_number, result in enumerate(
        results,
        start=1
    ):

        data = result["data"]
        metadata = result["metadata"]

        resolved, unresolved = (
        split_resolved_and_unresolved(data)
        )

        print(
                    f"\nResolved rows:   "
                    f"{len(resolved)}"
                )
        
        print(
                    f"Unresolved rows: "
                    f"{len(unresolved)}"
                )
        
        if not unresolved.empty:
        
                print(
                    "\nFirst 5 unresolved rows:"
                )
        
                print(
                    unresolved.head(5).to_string(
                        index=False
                    )
                )

        print("\n")
        print("=" * 70)
        print(
            f"TABLE {table_number}"
        )
        print("=" * 70)

        print(
            f"Sheet:      "
            f"{metadata['sheet_name']}"
        )

        print(
            f"Header row: "
            f"{metadata['header_row']}"
        )

        print(
            f"Rows found: "
            f"{len(data)}"
        )

        print(
            "\nRecognized columns:"
        )

        for internal, original in (
            metadata[
                "recognized_columns"
            ].items()
        ):

            print(
                f"  {original}"
                f" -> "
                f"{internal}"
            )

        print(
            "\nUnknown columns:"
        )

        if metadata[
            "unknown_columns"
        ]:

            for column in metadata[
                "unknown_columns"
            ]:

                print(
                    f"  ? {column}"
                )

        else:

            print("  None")

        print(
            "\nDuplicate mappings:"
        )

        if metadata[
            "duplicate_mappings"
        ]:

            for internal, columns in (
                metadata[
                    "duplicate_mappings"
                ].items()
            ):

                print(
                    f"  {internal}: "
                    f"{columns}"
                )

        else:

            print("  None")

        print(
            "\nFirst 5 normalized rows:"
        )

        print(
            data.head(5).to_string(
                index=False
            )
        )


if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "\nUsage:"
        )

        print(
            "python -m "
            "tests.test_excel_reader "
            "\"PATH_TO_FILE.xlsx\""
        )

        sys.exit(1)

    test_excel_file(
        sys.argv[1]
    )

