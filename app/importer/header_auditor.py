from collections import defaultdict
from pathlib import Path

from app.importer.folder_indexer import (
    find_excel_files,
)

from app.importer.excel_reader import (
    read_excel_file,
)

from app.utils.audit_reports import (
    save_unknown_headers_report,
    save_unrecognized_files_report,
    save_unrecognized_unknown_headers_report,
)

import warnings

from openpyxl import load_workbook

from app.importer.normalizer import (
    build_alias_lookup,
    normalize_header,
)

def extract_candidate_unknown_headers(
    file_path,
    max_scan_rows=30
):
    """
    For a workbook where no product table was recognized,
    inspect the first rows of every sheet and choose the
    most likely header row.

    Returns:
        [
            {
                "header": "...",
                "sheet_name": "...",
                "row_number": 5,
            },
            ...
        ]
    """

    alias_lookup = build_alias_lookup()

    results = []

    with warnings.catch_warnings():

        warnings.filterwarnings(
            "ignore",
            message=(
                "Print area cannot be set to "
                "Defined name:.*"
            ),
            category=UserWarning
        )

        workbook = load_workbook(
            file_path,
            read_only=True,
            data_only=True
        )

    try:

        for worksheet in workbook.worksheets:

            best_row_number = None
            best_headers = []
            best_score = 0

            max_row = min(
                worksheet.max_row or 0,
                max_scan_rows
            )

            for row_number in range(
                1,
                max_row + 1
            ):

                values = [
                    cell.value
                    for cell in worksheet[
                        row_number
                    ]
                ]

                candidate_headers = []

                for value in values:

                    if value is None:
                        continue

                    # Headers are usually text.
                    if not isinstance(
                        value,
                        str
                    ):
                        continue

                    text = " ".join(
                        value.split()
                    ).strip()

                    if not text:
                        continue

                    # Avoid treating very long paragraph-like
                    # cells as column headings.
                    if len(text) > 120:
                        continue

                    candidate_headers.append(
                        text
                    )

                # A row with only one text cell is more
                # likely to be a title than a table header.
                if len(candidate_headers) < 2:
                    continue

                score = len(
                    candidate_headers
                )

                if score > best_score:

                    best_score = score

                    best_row_number = (
                        row_number
                    )

                    best_headers = (
                        candidate_headers
                    )

            # No reasonable candidate row found.
            if best_row_number is None:
                continue

            for header in best_headers:

                normalized = normalize_header(
                    header
                )

                # Only report headers that are NOT
                # already known aliases.
                if normalized in alias_lookup:
                    continue

                results.append(
                    {
                        "header": header,
                        "sheet_name": (
                            worksheet.title
                        ),
                        "row_number": (
                            best_row_number
                        ),
                    }
                )

    finally:

        workbook.close()

    return results

def audit_folder_headers(
    folder_path,
    progress_callback=None
):
    """
    Scan every supported Excel file in a folder
    specifically for alias/header analysis.

    This does NOT update the database.
    """

    folder_path = Path(
        folder_path
    ).resolve()

    excel_files = find_excel_files(
        folder_path
    )

    unknown_header_data = defaultdict(
        lambda: {
            "occurrences": 0,
            "files": set(),
            "locations": [],
            "data_rows": 0,
        }
    )

    unrecognized_files = []

    files_scanned = 0
    files_failed = 0
    tables_found = 0

    total_files = len(
        excel_files
    )

    unrecognized_unknown_header_data = defaultdict(
        lambda: {
            "occurrences": 0,
            "files": set(),
            "locations": [],
        }
    )

    # ==========================================
    # SCAN FILES
    # ==========================================

    for index, file_path in enumerate(
        excel_files,
        start=1
    ):

        if progress_callback:

            progress_callback(
                index - 1,
                total_files,
                f"Auditing: {file_path.name}"
            )

        try:

            tables = read_excel_file(
                file_path
            )

            files_scanned += 1

            # ==================================
            # NO RECOGNIZED TABLES
            # ==================================

            if not tables:

                unrecognized_files.append(
                    {
                        "file": str(
                            file_path
                        ),

                        "reason": (
                            "No recognized product "
                            "table found"
                        ),
                    }
                )

                # ==================================
                # LOOK FOR LIKELY UNKNOWN HEADERS
                # ==================================

                candidate_headers = (
                    extract_candidate_unknown_headers(
                        file_path
                    )
                )

                for candidate in candidate_headers:

                    header = candidate[
                        "header"
                    ]

                    sheet_name = candidate[
                        "sheet_name"
                    ]

                    row_number = candidate[
                        "row_number"
                    ]

                    data = (
                        unrecognized_unknown_header_data[
                            header
                        ]
                    )

                    data[
                        "occurrences"
                    ] += 1

                    data[
                        "files"
                    ].add(
                        str(file_path)
                    )

                    data[
                        "locations"
                    ].append(
                        (
                            str(file_path),
                            str(sheet_name),
                            row_number,
                        )
                    )

                continue

            # ==================================
            # RECOGNIZED TABLES
            # ==================================

            for table in tables:

                tables_found += 1

                metadata = table.get(
                    "metadata",
                    {}
                )

                sheet_name = (
                    metadata.get(
                        "sheet_name",
                        ""
                    )
                )

                unknown_columns = (
                    metadata.get(
                        "unknown_columns",
                        []
                    )
                )

                dataframe = table.get(
                    "data"
                )

                if dataframe is not None:
                    data_row_count = len(
                        dataframe
                    )
                else:
                    data_row_count = 0

                for column_name in (
                    unknown_columns
                ):

                    if not column_name:
                        continue

                    header = str(
                        column_name
                    ).strip()

                    if not header:
                        continue

                    data = (
                        unknown_header_data[
                            header
                        ]
                    )

                    data[
                        "occurrences"
                    ] += 1

                    data[
                        "data_rows"
                    ] += data_row_count

                    data[
                        "files"
                    ].add(
                        str(file_path)
                    )

                    data[
                        "locations"
                    ].append(
                        (
                            str(file_path),
                            str(sheet_name),
                        )
                    )

        except Exception as error:

            files_failed += 1

            unrecognized_files.append(
                {
                    "file": str(
                        file_path
                    ),

                    "reason": (
                        f"Audit failed: "
                        f"{error}"
                    ),
                }
            )

        if progress_callback:

            progress_callback(
                index,
                total_files,
                f"Audited: {file_path.name}"
            )

    # ==========================================
    # BUILD UNKNOWN HEADER RESULTS
    # ==========================================

    unknown_headers = {}

    for header, data in (
        unknown_header_data.items()
    ):

        unknown_headers[header] = {
            "occurrences": data[
                "occurrences"
            ],

            "file_count": len(
                data["files"]
            ),

            "data_rows": data.get(
                "data_rows",
                0
            ),

            "locations": data[
                "locations"
            ],
        }

    unrecognized_unknown_headers = {}

    for header, data in (
        unrecognized_unknown_header_data.items()
    ):

        unrecognized_unknown_headers[
            header
        ] = {
            "occurrences": data[
                "occurrences"
            ],

            "file_count": len(
                data["files"]
            ),

            "locations": data[
                "locations"
            ],
        }

    # ==========================================
    # SAVE REPORTS
    # ==========================================

    unknown_report = save_unknown_headers_report(
        unknown_headers     
    )

    unrecognized_report = (
        save_unrecognized_files_report(
            unrecognized_files
        )
    )

    unrecognized_headers_report = (
        save_unrecognized_unknown_headers_report(
            unrecognized_unknown_headers
        )
    )

    # ==========================================
    # RESULT
    # ==========================================

    return {
        "files_found": total_files,
        "files_scanned": files_scanned,
        "files_failed": files_failed,
        "tables_found": tables_found,

        "unique_unknown_headers": len(
            unknown_headers
        ),

        "unrecognized_files": len(
            unrecognized_files
        ),

        "unknown_report": str(
            unknown_report
        ),

        "unrecognized_report": str(
            unrecognized_report
        ),

        "unique_unrecognized_unknown_headers": len(
            unrecognized_unknown_headers
        ),

        "unrecognized_headers_report": str(
            unrecognized_headers_report
        ),
    }