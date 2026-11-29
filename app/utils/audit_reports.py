import csv
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

LOG_DIR = (
    BASE_DIR
    / "logs"
)


def normalize_header_text(value):
    """
    Normalize a header for easier comparison
    in audit reports.
    """

    if value is None:
        return ""

    return " ".join(
        str(value).split()
    ).lower()


def save_unknown_headers_report(
    unknown_headers
):
    """
    Save all unknown headers discovered during
    the latest database update.
    """

    LOG_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path = (
        LOG_DIR
        / "unknown_headers.csv"
    )

    rows = []

    for header, data in (
        unknown_headers.items()
    ):

        locations = data.get(
            "locations",
            []
        )

        example_file = ""
        example_sheet = ""

        if locations:

            example_file = locations[
                0
            ][0]

            example_sheet = locations[
                0
            ][1]

        rows.append(
            {
                "header": header,

                "normalized_header": (
                    normalize_header_text(
                        header
                    )
                ),

                "occurrences": data.get(
                    "occurrences",
                    0
                ),

                "file_count": data.get(
                    "file_count",
                    0
                ),

                "data_rows": data.get(
                    "data_rows",
                    0
                ),

                "example_file": (
                    example_file
                ),

                "example_sheet": (
                    example_sheet
                ),
            }
        )

    # Headers affecting the most data rows first.
    rows.sort(
        key=lambda row: (
            row["data_rows"],
            row["file_count"],
            row["occurrences"],
        ),
        reverse=True
    )

    with open(
        report_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "header",
                "normalized_header",
                "occurrences",
                "file_count",
                "data_rows",
                "example_file",
                "example_sheet",
            ]
        )

        writer.writeheader()

        writer.writerows(
            rows
        )

    return report_path

def save_unrecognized_files_report(
    unrecognized_files
):
    """
    Save files that could not produce a usable
    product table during the latest audit.
    """

    LOG_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path = (
        LOG_DIR
        / "unrecognized_files.csv"
    )

    with open(
        report_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "file",
                "reason",
            ]
        )

        writer.writeheader()

        writer.writerows(
            unrecognized_files
        )

    return report_path

def save_unrecognized_files_report(
    unrecognized_files
):
    """
    Save files that could not produce a usable
    product table during the latest update.
    """

    LOG_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path = (
        LOG_DIR
        / "unrecognized_files.csv"
    )

    with open(
        report_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "file",
                "reason",
            ]
        )

        writer.writeheader()

        writer.writerows(
            unrecognized_files
        )

    return report_path  

def save_unrecognized_unknown_headers_report(
    unknown_headers
):
    """
    Save candidate unknown headers found only
    in completely unrecognized workbooks.
    """

    LOG_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path = (
        LOG_DIR
        / "unrecognized_unknown_headers.csv"
    )

    rows = []

    for header, data in (
        unknown_headers.items()
    ):

        locations = data.get(
            "locations",
            []
        )

        example_file = ""
        example_sheet = ""
        example_row = ""

        if locations:

            example_file = (
                locations[0][0]
            )

            example_sheet = (
                locations[0][1]
            )

            example_row = (
                locations[0][2]
            )

        rows.append(
            {
                "header": header,

                "normalized_header": (
                    normalize_header_text(
                        header
                    )
                ),

                "occurrences": data.get(
                    "occurrences",
                    0
                ),

                "file_count": data.get(
                    "file_count",
                    0
                ),

                "example_file": (
                    example_file
                ),

                "example_sheet": (
                    example_sheet
                ),

                "example_row": (
                    example_row
                ),
            }
        )

    rows.sort(
        key=lambda row: (
            row["file_count"],
            row["occurrences"],
        ),
        reverse=True
    )

    with open(
        report_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "header",
                "normalized_header",
                "occurrences",
                "file_count",
                "example_file",
                "example_sheet",
                "example_row",
            ]
        )

        writer.writeheader()

        writer.writerows(
            rows
        )

    return report_path