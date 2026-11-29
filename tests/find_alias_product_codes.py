from pathlib import Path

from openpyxl import load_workbook

from app.importer.normalizer import normalize_header


import argparse

parser = argparse.ArgumentParser()
parser.add_argument(
    "source_folder",
    type=Path,
    help="Folder containing sample Excel files"
)

args = parser.parse_args()
SOURCE_FOLDER = args.source_folder.resolve()

TARGET_ALIAS = "mãvậttư"

MAX_HEADER_ROWS = 30
MAX_COLUMNS = 200
MAX_VALUES_PER_MATCH = 10


def find_alias_product_codes():
    target = normalize_header(
        TARGET_ALIAS
    )

    print(
        f"Searching for alias: {TARGET_ALIAS!r}"
    )

    print(
        f"Normalized as: {target!r}"
    )

    matches_found = 0

    excel_files = [
        path
        for path in SOURCE_FOLDER.rglob("*")
        if (
            path.suffix.lower()
            in {".xlsx", ".xlsm"}
            and not path.name.startswith("~$")
        )
    ]

    print(
        f"Excel files found: {len(excel_files)}"
    )

    for file_path in excel_files:

        try:
            workbook = load_workbook(
                file_path,
                read_only=True,
                data_only=True,
                keep_links=False,
            )

        except Exception as error:
            print(
                f"\nFAILED TO OPEN: {file_path}"
            )
            print(
                f"Reason: {error}"
            )
            continue

        try:

            for worksheet in workbook.worksheets:

                max_col = min(
                    worksheet.max_column or 1,
                    MAX_COLUMNS,
                )

                rows = worksheet.iter_rows(
                    min_row=1,
                    max_row=MAX_HEADER_ROWS,
                    min_col=1,
                    max_col=max_col,
                    values_only=True,
                )

                for row_number, row_values in enumerate(
                    rows,
                    start=1,
                ):

                    for column_number, value in enumerate(
                        row_values,
                        start=1,
                    ):

                        if value is None:
                            continue

                        if (
                            normalize_header(value)
                            != target
                        ):
                            continue

                        matches_found += 1

                        print(
                            "\n"
                            + "=" * 80
                        )

                        print(
                            f"FILE:  {file_path}"
                        )

                        print(
                            f"SHEET: {worksheet.title}"
                        )

                        print(
                            f"STATE: {worksheet.sheet_state}"
                        )

                        print(
                            f"HEADER ROW: {row_number}"
                        )

                        print(
                            f"COLUMN: {column_number}"
                        )

                        print(
                            f"HEADER VALUE: {value!r}"
                        )

                        print(
                            "\nSample product codes:"
                        )

                        values_found = 0

                        value_rows = worksheet.iter_rows(
                            min_row=row_number + 1,
                            min_col=column_number,
                            max_col=column_number,
                            values_only=True,
                        )

                        for excel_row, value_row in enumerate(
                            value_rows,
                            start=row_number + 1,
                        ):

                            product_code = value_row[0]

                            if product_code is None:
                                continue

                            text = str(
                                product_code
                            ).strip()

                            if not text:
                                continue

                            print(
                                f"  Row {excel_row}: "
                                f"{text}"
                            )

                            values_found += 1

                            if (
                                values_found
                                >= MAX_VALUES_PER_MATCH
                            ):
                                break

        finally:
            workbook.close()

    print(
        "\n"
        + "=" * 80
    )

    print(
        f"Alias occurrences found: "
        f"{matches_found}"
    )


if __name__ == "__main__":
    find_alias_product_codes()
    