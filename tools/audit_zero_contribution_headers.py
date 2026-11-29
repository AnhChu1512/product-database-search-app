import csv
import shutil
import warnings

from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import load_workbook

from app.database.db import get_connection

from app.importer.folder_indexer import (
    find_excel_files,
    get_failed_files,
    normalize_path_key,
)

from app.importer.normalizer import (
    build_alias_lookup,
    normalize_header,
)

from app.importer.excel_reader import (
    detect_header_row,
    is_xlsx_content_with_wrong_extension,
)

from app.importer.legacy_xls_fallback import (
    convert_legacy_xls_to_xlsx,
    is_legacy_xls_binary,
)

from app.utils.settings import (
    get_source_folder,
)

MAX_HEADER_SCAN_ROWS = 30
MAX_HEADER_SCAN_COLUMNS = 200

MAX_HEADER_TEXT_LENGTH = 120

MAX_CONSECUTIVE_BLANK_ROWS = 5

MAX_EXAMPLE_LOCATIONS = 3

def has_value(value):
    """
    Return True when an Excel cell contains
    meaningful content.
    """

    if value is None:
        return False

    if isinstance(value, str):

        return bool(
            value.strip()
        )

    return True

def get_zero_contribution_files():
    """
    Return current source-folder Excel files that:

    - are successfully represented in source_files;
    - currently contribute zero resolved records;
    - currently contribute zero unresolved records;
    - are not currently marked as failed.

    The source_files ignore_hidden_sheets setting is
    returned as well so the audit uses the same mode
    as the import that produced the database state.
    """

    source_folder = get_source_folder()

    if not source_folder:

        raise RuntimeError(
            "No source folder is configured."
        )

    current_files = find_excel_files(
        source_folder
    )

    current_by_key = {
        normalize_path_key(file_path):
            file_path

        for file_path
        in current_files
    }

    failed_files = get_failed_files()

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                s.source_file_id,
                s.file_path,
                s.ignore_hidden_sheets

            FROM source_files AS s

            WHERE NOT EXISTS (
                SELECT 1

                FROM product_records AS p

                WHERE
                    p.source_file_id
                    = s.source_file_id
            )

            AND NOT EXISTS (
                SELECT 1

                FROM unresolved_records AS u

                WHERE
                    u.source_file_id
                    = s.source_file_id
            )
            """
        ).fetchall()

    finally:

        connection.close()

    results = []

    for row in rows:

        path_key = normalize_path_key(
            row["file_path"]
        )

        # Ignore stale database entries that are
        # no longer in the current source folder.
        current_path = current_by_key.get(
            path_key
        )

        if current_path is None:
            continue

        # A failed import is a separate category.
        # Do not treat it as "successfully scanned
        # but contributed no usable data".
        if path_key in failed_files:
            continue

        results.append(
            {
                "file_path": current_path,

                "ignore_hidden_sheets": bool(
                    row[
                        "ignore_hidden_sheets"
                    ]
                ),
            }
        )

    return results

def prepare_audit_workbook(
    file_path,
    temporary_directory
):
    """
    Return an XLSX-compatible path that openpyxl
    can inspect without modifying the source file.
    """

    file_path = Path(
        file_path
    ).resolve()

    temporary_directory = Path(
        temporary_directory
    )

    # -----------------------------------------
    # LEGACY BIFF / XLS
    # -----------------------------------------

    if is_legacy_xls_binary(
        file_path
    ):

        converted_path = (
            temporary_directory
            / (
                file_path.stem
                + "__audit_converted.xlsx"
            )
        )

        convert_legacy_xls_to_xlsx(
            file_path,
            converted_path,
        )

        return converted_path

    # -----------------------------------------
    # XLSX CONTENT NAMED .XLS
    # -----------------------------------------

    if (
        file_path.suffix.lower() == ".xls"
        and
        is_xlsx_content_with_wrong_extension(
            file_path
        )
    ):

        converted_path = (
            temporary_directory
            / (
                file_path.stem
                + "__audit_extension_fixed.xlsx"
            )
        )

        shutil.copy2(
            file_path,
            converted_path,
        )

        return converted_path

    return file_path

def get_header_text(value):
    """
    Convert a possible Excel header cell into
    clean display text.

    Returns None when the cell is not a reasonable
    header candidate.
    """

    if value is None:
        return None

    if not isinstance(
        value,
        str
    ):
        return None

    text = " ".join(
        value.split()
    ).strip()

    if not text:
        return None

    if len(text) > MAX_HEADER_TEXT_LENGTH:
        return None

    return text

def detect_candidate_header_row(
    worksheet,
    alias_lookup
):
    """
    Find the most likely header row.

    First use the application's normal header detector.
    If that fails, fall back to the row containing the
    strongest collection of header-like text cells.
    """

    normal_result = detect_header_row(
        worksheet
    )

    if normal_result is not None:

        return {
            "header_row": normal_result[
                "header_row"
            ],

            "method": "normal_detector",
        }

    max_row = min(
        worksheet.max_row or 0,
        MAX_HEADER_SCAN_ROWS,
    )

    max_column = min(
        worksheet.max_column or 1,
        MAX_HEADER_SCAN_COLUMNS,
    )

    best_candidate = None

    rows = worksheet.iter_rows(
        min_row=1,
        max_row=max_row,
        min_col=1,
        max_col=max_column,
        values_only=True,
    )

    for row_number, row_values in enumerate(
        rows,
        start=1
    ):

        header_cells = []

        known_alias_count = 0

        for value in row_values:

            header_text = get_header_text(
                value
            )

            if header_text is None:
                continue

            header_cells.append(
                header_text
            )

            normalized = normalize_header(
                header_text
            )

            if normalized in alias_lookup:

                known_alias_count += 1

        # One text cell is usually a title,
        # not a table heading.
        if len(header_cells) < 2:
            continue

        # Known aliases provide strong evidence,
        # while additional text headers also help.
        score = (
            known_alias_count * 5
            + len(header_cells)
        )

        candidate = {
            "header_row": row_number,
            "score": score,
            "header_count": len(
                header_cells
            ),
            "known_alias_count":
                known_alias_count,
            "method": "fallback",
        }

        if (
            best_candidate is None
            or
            candidate["score"]
            > best_candidate["score"]
        ):

            best_candidate = candidate

    return best_candidate

def inspect_data_region(
    worksheet,
    header_row,
    candidate_columns
):
    """
    Estimate the table region below a candidate
    header row.

    Returns:
        first_data_row
        last_data_row
        table_row_count
        values_by_column
    """

    values_by_column = {
        column_number: 0

        for column_number
        in candidate_columns
    }

    first_data_row = None
    last_data_row = None

    table_row_count = 0

    blank_streak = 0
    data_started = False

    for row_number in range(
        header_row + 1,
        (worksheet.max_row or header_row) + 1
    ):

        row_has_value = False

        for column_number in candidate_columns:

            value = worksheet.cell(
                row=row_number,
                column=column_number,
            ).value

            if has_value(value):

                row_has_value = True

                values_by_column[
                    column_number
                ] += 1

        if row_has_value:

            if first_data_row is None:

                first_data_row = (
                    row_number
                )

            last_data_row = row_number

            table_row_count += 1

            blank_streak = 0
            data_started = True

        else:

            if not data_started:
                continue

            blank_streak += 1

            if (
                blank_streak
                >= MAX_CONSECUTIVE_BLANK_ROWS
            ):
                break

    return {
        "first_data_row":
            first_data_row,

        "last_data_row":
            last_data_row,

        "table_row_count":
            table_row_count,

        "values_by_column":
            values_by_column,
    }

def audit_workbook(
    source_file_path,
    ignore_hidden_sheets=False
):
    """
    Find unknown column headers in one workbook.

    Only headers not present in the current
    excel_formats alias lookup are returned.
    """

    source_file_path = Path(
        source_file_path
    ).resolve()

    alias_lookup = build_alias_lookup()

    results = []

    with TemporaryDirectory() as temp_dir:

        audit_path = prepare_audit_workbook(
            source_file_path,
            temp_dir,
        )

        with warnings.catch_warnings():

            warnings.filterwarnings(
                "ignore",
                message=(
                    "Print area cannot be set to "
                    "Defined name:.*"
                ),
                category=UserWarning,
            )

            workbook = load_workbook(
                audit_path,
                read_only=False,
                data_only=True,
            )

        try:

            for worksheet in (
                workbook.worksheets
            ):

                if (
                    ignore_hidden_sheets
                    and
                    worksheet.sheet_state
                    != "visible"
                ):
                    continue

                candidate = (
                    detect_candidate_header_row(
                        worksheet,
                        alias_lookup,
                    )
                )

                if candidate is None:
                    continue

                header_row = candidate[
                    "header_row"
                ]

                max_column = min(
                    worksheet.max_column or 1,
                    MAX_HEADER_SCAN_COLUMNS,
                )

                candidate_columns = []

                headers_by_column = {}

                for column_number in range(
                    1,
                    max_column + 1
                ):

                    value = worksheet.cell(
                        row=header_row,
                        column=column_number,
                    ).value

                    header_text = (
                        get_header_text(
                            value
                        )
                    )

                    if header_text is None:
                        continue

                    candidate_columns.append(
                        column_number
                    )

                    headers_by_column[
                        column_number
                    ] = header_text

                if len(candidate_columns) < 2:
                    continue

                region = inspect_data_region(
                    worksheet,
                    header_row,
                    candidate_columns,
                )

                for (
                    column_number,
                    header_text
                ) in headers_by_column.items():

                    normalized = normalize_header(
                        header_text
                    )

                    if not normalized:
                        continue

                    # This is the crucial alias test.
                    if normalized in alias_lookup:
                        continue

                    affected_rows = (
                        region[
                            "values_by_column"
                        ].get(
                            column_number,
                            0
                        )
                    )

                    results.append(
                        {
                            "header":
                                header_text,

                            "normalized_header":
                                normalized,

                            "file":
                                str(
                                    source_file_path
                                ),

                            "sheet":
                                worksheet.title,

                            "header_row":
                                header_row,

                            "column_number":
                                column_number,

                            "first_data_row":
                                region[
                                    "first_data_row"
                                ],

                            "last_data_row":
                                region[
                                    "last_data_row"
                                ],

                            "estimated_table_rows":
                                region[
                                    "table_row_count"
                                ],

                            "affected_rows":
                                affected_rows,

                            "detection_method":
                                candidate[
                                    "method"
                                ],
                        }
                    )

        finally:

            workbook.close()

    return results

def aggregate_unknown_headers(
    occurrences
):
    """
    Aggregate unknown headers by their normalized form.
    """

    grouped = defaultdict(
        lambda: {
            "raw_headers": defaultdict(int),
            "occurrences": 0,
            "files": set(),
            "sheets": set(),
            "affected_rows": 0,
            "estimated_table_rows": 0,
            "locations": [],
        }
    )

    for occurrence in occurrences:

        key = occurrence[
            "normalized_header"
        ]

        data = grouped[key]

        data["raw_headers"][
            occurrence["header"]
        ] += 1

        data["occurrences"] += 1

        data["files"].add(
            occurrence["file"]
        )

        data["sheets"].add(
            (
                occurrence["file"],
                occurrence["sheet"],
            )
        )

        data["affected_rows"] += (
            occurrence[
                "affected_rows"
            ]
        )

        data[
            "estimated_table_rows"
        ] += occurrence[
            "estimated_table_rows"
        ]

        data["locations"].append(
            occurrence
        )

    return grouped

def save_report(
    grouped_headers,
    output_path
):
    """
    Save the aggregated zero-contribution
    unknown-header report.
    """

    output_path = Path(
        output_path
    ).resolve()

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    rows = []

    for (
        normalized_header,
        data
    ) in grouped_headers.items():

        raw_header = max(
            data["raw_headers"],
            key=data[
                "raw_headers"
            ].get,
        )

        locations = sorted(
            data["locations"],
            key=lambda item: (
                -item[
                    "affected_rows"
                ],
                item["file"],
                item["sheet"],
            ),
        )

        example = (
            locations[0]
            if locations
            else {}
        )

        example_strings = []

        for location in (
            locations[
                :MAX_EXAMPLE_LOCATIONS
            ]
        ):

            example_strings.append(
                (
                    f"{location['file']} | "
                    f"{location['sheet']} | "
                    f"header row "
                    f"{location['header_row']} | "
                    f"column "
                    f"{location['column_number']} | "
                    f"affected "
                    f"{location['affected_rows']}"
                )
            )

        rows.append(
            {
                "header":
                    raw_header,

                "normalized_header":
                    normalized_header,

                "occurrences":
                    data[
                        "occurrences"
                    ],

                "file_count":
                    len(
                        data["files"]
                    ),

                "sheet_count":
                    len(
                        data["sheets"]
                    ),

                "estimated_affected_rows":
                    data[
                        "affected_rows"
                    ],

                "estimated_table_rows":
                    data[
                        "estimated_table_rows"
                    ],

                "example_file":
                    example.get(
                        "file",
                        ""
                    ),

                "example_sheet":
                    example.get(
                        "sheet",
                        ""
                    ),

                "example_header_row":
                    example.get(
                        "header_row",
                        ""
                    ),

                "example_column":
                    example.get(
                        "column_number",
                        ""
                    ),

                "example_first_data_row":
                    example.get(
                        "first_data_row",
                        ""
                    ),

                "example_last_data_row":
                    example.get(
                        "last_data_row",
                        ""
                    ),

                "example_affected_rows":
                    example.get(
                        "affected_rows",
                        0
                    ),

                "examples":
                    " ; ".join(
                        example_strings
                    ),
            }
        )

    rows.sort(
        key=lambda row: (
            row[
                "estimated_affected_rows"
            ],
            row["file_count"],
            row["occurrences"],
        ),
        reverse=True,
    )

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "header",
                "normalized_header",
                "occurrences",
                "file_count",
                "sheet_count",
                "estimated_affected_rows",
                "estimated_table_rows",
                "example_file",
                "example_sheet",
                "example_header_row",
                "example_column",
                "example_first_data_row",
                "example_last_data_row",
                "example_affected_rows",
                "examples",
            ],
        )

        writer.writeheader()

        writer.writerows(
            rows
        )

    return output_path

def run_audit():
    """
    Run the complete zero-contribution
    unknown-header audit.
    """

    zero_contribution_files = (
        get_zero_contribution_files()
    )

    print(
        "Zero-contribution files to audit:",
        len(zero_contribution_files),
    )

    all_occurrences = []

    failed_audits = []

    for index, item in enumerate(
        zero_contribution_files,
        start=1,
    ):

        file_path = item[
            "file_path"
        ]

        print(
            f"[{index}/"
            f"{len(zero_contribution_files)}] "
            f"{file_path.name}"
        )

        try:

            results = audit_workbook(
                file_path,
                ignore_hidden_sheets=(
                    item[
                        "ignore_hidden_sheets"
                    ]
                ),
            )

            all_occurrences.extend(
                results
            )

        except Exception as error:

            failed_audits.append(
                (
                    str(file_path),
                    str(error),
                )
            )

            print(
                "  AUDIT FAILED:",
                error,
            )

    grouped = (
        aggregate_unknown_headers(
            all_occurrences
        )
    )

    output_path = (
        Path.cwd()
        / "audit_exports"
        / (
            "zero_contribution_"
            "unknown_headers.csv"
        )
    )

    report_path = save_report(
        grouped,
        output_path,
    )

    print()
    print(
        "Files audited:",
        len(
            zero_contribution_files
        ),
    )

    print(
        "Unknown header occurrences:",
        len(all_occurrences),
    )

    print(
        "Unique unknown headers:",
        len(grouped),
    )

    print(
        "Audit failures:",
        len(failed_audits),
    )

    print()
    print(
        "Report:",
        report_path,
    )

    if failed_audits:

        print()
        print("FAILED AUDITS:")

        for (
            file_path,
            error
        ) in failed_audits:

            print(
                file_path,
                "->",
                error,
            )


if __name__ == "__main__":

    run_audit()