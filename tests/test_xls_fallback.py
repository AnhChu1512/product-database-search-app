from pathlib import Path

from app.importer.excel_reader import (
    read_excel_file,
)

from app.importer.legacy_xls_fallback import (
    is_legacy_xls_binary,
)


ROOT = Path("sample_data").resolve()

def main():

    legacy_files = []

    for file_path in ROOT.rglob(
        "*"
    ):

        if not file_path.is_file():
            continue

        if file_path.suffix.lower() != ".xlsx":
            continue

        if is_legacy_xls_binary(
            file_path
        ):

            legacy_files.append(
                file_path
            )

    print(
        "Legacy Excel files found:",
        len(legacy_files)
    )

    for file_path in legacy_files:

        print(
            "\n"
            + "=" * 80
        )

        print(
            "FILE:",
            file_path
        )

        try:

            results = read_excel_file(
                file_path,
                ignore_hidden_sheets=True
            )

            print(
                "SUCCESS"
            )

            print(
                "Tables:",
                len(results)
            )

            for result in results:

                metadata = result.get(
                    "metadata",
                    {}
                )

                dataframe = result.get(
                    "data"
                )

                print(
                    "  Sheet:",
                    metadata.get(
                        "sheet_name"
                    )
                )

                print(
                    "  Rows:",
                    (
                        len(dataframe)
                        if dataframe is not None
                        else 0
                    )
                )

                print(
                    "  Legacy fallback:",
                    metadata.get(
                        "legacy_xls_fallback"
                    )
                )

        except Exception as error:

            print(
                "FAILED"
            )

            print(
                type(error).__name__,
                ":",
                error,
            )


if __name__ == "__main__":
    main()