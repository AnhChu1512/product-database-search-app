from pathlib import Path

from app.importer.excel_reader import (
    read_excel_file,
    is_xlsx_content_with_wrong_extension,
)


ROOT = Path("sample_data").resolve()

matches = [
    path
    for path in ROOT.rglob("*")
    if (
        path.is_file()
        and "TRANE-1" in path.name
    )
]

print(
    "Matches:",
    len(matches)
)

for path in matches:

    print()
    print(
        "FILE:",
        path
    )

    print(
        "Actually XLSX:",
        is_xlsx_content_with_wrong_extension(
            path
        )
    )

    try:

        results = read_excel_file(
            path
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
                "Sheet:",
                metadata.get(
                    "sheet_name"
                )
            )

            print(
                "Rows:",
                (
                    len(dataframe)
                    if dataframe is not None
                    else 0
                )
            )

            print(
                "Wrong-extension fallback:",
                metadata.get(
                    "wrong_extension_fallback"
                )
            )

    except Exception as error:

        print(
            "FAILED:",
            type(error).__name__,
            ":",
            error
        )