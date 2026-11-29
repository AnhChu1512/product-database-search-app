from pathlib import Path

import pandas as pd
from openpyxl import load_workbook


import shutil
import zipfile
from tempfile import TemporaryDirectory

from app.importer.legacy_xls_fallback import (
    convert_legacy_xls_to_xlsx,
    is_legacy_xls_binary,
)           

from app.importer.normalizer import (
    normalize_header,
    build_alias_lookup,
    normalize_row,
)

from app.importer.row_validator import (
    validate_row,
)

from app.importer.format_config import get_required_fields

IDENTIFIER_FIELDS = {
    "product_code",
    "part_number",
    "name",
    "description",
}

# How many rows at the top of each worksheet we inspect
# when trying to locate the header.
MAX_HEADER_SCAN_ROWS = 30
MAX_HEADER_SCAN_COLUMNS = 200

def detect_header_row(worksheet):
    """
    Try to identify the header row of a worksheet.

    A valid table must contain at least one identifying field:

        product_code
        name
        description

    Product code is NOT required.

    Returns the strongest candidate header row,
    or None if no suitable row is found.
    """

    alias_lookup = build_alias_lookup()

    best_candidate = None

    
    max_row = min(
        worksheet.max_row or MAX_HEADER_SCAN_ROWS,
        MAX_HEADER_SCAN_ROWS
    )

    max_column = min(
        worksheet.max_column or MAX_HEADER_SCAN_COLUMNS,
        MAX_HEADER_SCAN_COLUMNS
    )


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

        detected_fields = {}

        for column_number, value in enumerate(
            row_values,
            start=1
        ):

            normalized = normalize_header(value)

            if not normalized:
                continue

            internal_field = alias_lookup.get(normalized)

            if internal_field is not None:
                detected_fields[column_number] = internal_field

        unique_fields = set(
            detected_fields.values()
        )

        identifier_fields = (
            unique_fields & IDENTIFIER_FIELDS
        )

        # At least one field must identify what the row describes.
        if not identifier_fields:
            continue

        # Give identifying fields extra weight.
        #
        # Example:
        # product_code + description should rank more strongly
        # than origin + description.
        score = (
            len(unique_fields)
            + (2 * len(identifier_fields))
        )

        candidate = {
            "header_row": row_number,
            "score": score,
            "mapped_fields": detected_fields,
            "identifier_fields": sorted(
                identifier_fields
            ),
        }

        if best_candidate is None:

            best_candidate = candidate

        elif candidate["score"] > best_candidate["score"]:

            best_candidate = candidate

    return best_candidate

def is_xlsx_content_with_wrong_extension(
    file_path
):
    """
    Return True when a file is actually a modern
    XLSX ZIP package even though its filename may
    use the wrong extension, such as .xls.
    """

    file_path = Path(
        file_path
    )

    try:

        if not zipfile.is_zipfile(
            file_path
        ):
            return False

        with zipfile.ZipFile(
            file_path,
            "r"
        ) as archive:

            names = set(
                archive.namelist()
            )

        return (
            "xl/workbook.xml" in names
            and
            "[Content_Types].xml" in names
        )

    except (
        OSError,
        zipfile.BadZipFile,
    ):
        return False

def inspect_workbook(
    file_path,
    ignore_hidden_sheets=False
):
    """
    Inspect every worksheet in an Excel workbook.

    Returns information about sheets where a recognizable
    product table header was found.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Excel file does not exist:\n{file_path}"
        )

    if file_path.suffix.lower() not in {
        ".xlsx",
        ".xlsm"
    }:
        raise ValueError(
            f"Unsupported file type: {file_path.suffix}\n"
            "MVP currently supports .xlsx and .xlsm."
        )

    workbook = load_workbook(
        file_path,
        read_only=True,
        data_only=True
    )

    results = []

    try:

        for worksheet in workbook.worksheets:

            if (
                ignore_hidden_sheets
                and worksheet.sheet_state != "visible"
            ):
                continue

            header_result = detect_header_row(
                worksheet
            )

            if header_result is None:
                continue

            results.append(
                {
                    "sheet_name": worksheet.title,
                    "header_row": header_result["header_row"],
                    "score": header_result["score"],
                    "mapped_fields":
                        header_result["mapped_fields"],
                }
            )

    finally:
        workbook.close()

    return results

def read_product_sheet(
    file_path,
    sheet_name,
    header_row
):
    """
    Read one Excel table after its header row has
    already been identified.

    Returns:
        normalized_dataframe
        metadata
    """

    dataframe = pd.read_excel(
        file_path,
        sheet_name=sheet_name,

        # pandas counts from zero
        header=header_row - 1,

        dtype=object,
        engine="openpyxl",
    )

    alias_lookup = build_alias_lookup()

    recognized_columns = {}
    unknown_columns = []
    duplicate_mappings = {}

    # --------------------------------------------------
    # MAP EXCEL COLUMNS
    # --------------------------------------------------

    for column in dataframe.columns:

        normalized_header = normalize_header(column)

        internal_field = alias_lookup.get(
            normalized_header
        )

        if internal_field is None:

            unknown_columns.append(
                str(column)
            )

            continue

        if internal_field in recognized_columns:

            duplicate_mappings.setdefault(
                internal_field,
                []
            )

            duplicate_mappings[
                internal_field
            ].append(
                str(column)
            )

            continue

        recognized_columns[
            internal_field
        ] = column

    # --------------------------------------------------
    # CREATE STANDARDIZED DATAFRAME
    # --------------------------------------------------

    normalized_dataframe = pd.DataFrame()

    for internal_field, excel_column in (
        recognized_columns.items()
    ):

        normalized_dataframe[
            internal_field
        ] = dataframe[
            excel_column
        ]

        validated_rows = []

    # --------------------------------------------------
    # STORE ORIGINAL EXCEL ROW NUMBER
    # --------------------------------------------------

    normalized_dataframe[
        "_excel_row"
    ] = [
        header_row + 1 + index
        for index in range(
            len(normalized_dataframe)
        )
    ]

    metadata = {
        "sheet_name": sheet_name,
        "header_row": header_row,
        "recognized_columns": {
            internal: str(original)
            for internal, original
            in recognized_columns.items()
        },
        "unknown_columns": unknown_columns,
        "duplicate_mappings":
            duplicate_mappings,
    }

    # --------------------------------------------------
    # REMOVE COMPLETELY EMPTY ROWS
    # --------------------------------------------------

    data_columns = [
        column
        for column in normalized_dataframe.columns
        if column != "_excel_row"
    ]

    # --------------------------------------------------
    # KEEP ROWS THAT CONTAIN AT LEAST ONE IDENTIFIER
    # --------------------------------------------------

    identifier_columns = [
        field
        for field in IDENTIFIER_FIELDS
        if field in normalized_dataframe.columns
    ]

    if not identifier_columns:

        normalized_dataframe = (
            normalized_dataframe.iloc[0:0]
        )

    else:

        has_identifier = pd.Series(
            False,
            index=normalized_dataframe.index
        )

        for field in identifier_columns:

            values = normalized_dataframe[field]

            field_has_value = (
                values.notna()
                &
                values.astype(str)
                .str.strip()
                .ne("")
            )

            has_identifier = (
                has_identifier
                | field_has_value
            )

        normalized_dataframe = (
            normalized_dataframe[
                has_identifier
            ]
            .copy()
            .reset_index(drop=True)
        )

    # --------------------------------------------------
    # CLEAN PRODUCT CODE WHEN PRESENT
    # --------------------------------------------------

    if "product_code" in normalized_dataframe.columns:

        def clean_product_code(value):

            if pd.isna(value):
                return None

            value = str(value).strip()

            if not value:
                return None

            return value

        normalized_dataframe[
            "product_code"
        ] = normalized_dataframe[
            "product_code"
        ].apply(clean_product_code)

    normalized_rows = []
    
    for _, row in (
            normalized_dataframe.iterrows()
        ):
    
            cleaned = normalize_row(
                row
            )
    
            normalized_rows.append(
                cleaned
            )
    
    normalized_dataframe = pd.DataFrame(
            normalized_rows
        )

    for _, row in (
        normalized_dataframe.iterrows()
    ):

        row_dict = row.to_dict()

        validation = validate_row(
            row_dict
        )

        row_dict[
            "_classification"
        ] = validation[
            "classification"
        ]

        row_dict[
            "_valid"
        ] = validation[
            "valid"
        ]

        row_dict[
            "_errors"
        ] = validation[
            "errors"
        ]

        row_dict[
            "_warnings"
        ] = validation[
            "warnings"
        ]

        validated_rows.append(
            row_dict
        )

    normalized_dataframe = pd.DataFrame(
        validated_rows
    )

    return normalized_dataframe, metadata
    
        # --------------------------------------------------
        # NORMALIZE CELL VALUES
        # --------------------------------------------------

def read_excel_file(
    file_path,
    ignore_hidden_sheets=False
):
    """
    Inspect an Excel workbook, locate product tables,
    and return normalized data from every recognized sheet.
    """

    # ---------------------------------------------
    # XLSX CONTENT WITH WRONG FILE EXTENSION
    # ---------------------------------------------

    source_path = Path(
        file_path
    )

    if (
        source_path.suffix.lower() == ".xls"
        and is_xlsx_content_with_wrong_extension(
            source_path
        )
    ):

        with TemporaryDirectory() as temp_dir:

            converted_path = (
                Path(temp_dir)
                / (
                    source_path.stem
                    + "__extension_fixed.xlsx"
                )
            )

            # Copy only. Do not modify the source.
            shutil.copy2(
                source_path,
                converted_path
            )

            results = read_excel_file(
                converted_path,
                ignore_hidden_sheets=(
                    ignore_hidden_sheets
                )
            )

            for result in results:

                metadata = result.get(
                    "metadata",
                    {}
                )

                metadata[
                    "wrong_extension_fallback"
                ] = True

                metadata[
                    "original_file_path"
                ] = str(
                    source_path
                )

            return results

    # ---------------------------------------------
    # LEGACY XLS FALLBACK
    # ---------------------------------------------

    if is_legacy_xls_binary(
        file_path
    ):

        with TemporaryDirectory() as temp_dir:

            original_path = Path(
                file_path
            )

            converted_path = (
                Path(temp_dir)
                / (
                    original_path.stem
                    + "__legacy_converted.xlsx"
                )
            )

            convert_legacy_xls_to_xlsx(
                original_path,
                converted_path
            )

            results = read_excel_file(
                converted_path,
                ignore_hidden_sheets=(
                    ignore_hidden_sheets
                )
            )

            for result in results:

                metadata = result.get(
                    "metadata",
                    {}
                )

                metadata[
                    "legacy_xls_fallback"
                ] = True

                metadata[
                    "original_file_path"
                ] = str(
                    original_path
                )

            return results              

    inspection = inspect_workbook(
        file_path,
        ignore_hidden_sheets=ignore_hidden_sheets
    )

    results = []

    for sheet_info in inspection:

        dataframe, metadata = (
            read_product_sheet(
                file_path=file_path,
                sheet_name=sheet_info[
                    "sheet_name"
                ],
                header_row=sheet_info[
                    "header_row"
                ],
            )
        )

        results.append(
            {
                "data": dataframe,
                "metadata": metadata,
            }
        )

    return results

def split_resolved_and_unresolved(
    dataframe
):
    """
    Split validated rows into resolved and unresolved.
    Invalid/ignored rows are excluded from both.
    """

    if dataframe.empty:

        return (
            dataframe.copy(),
            dataframe.copy()
        )

    if "_classification" not in (
        dataframe.columns
    ):

        raise ValueError(
            "Dataframe has not been validated."
        )

    resolved = (
        dataframe[
            (
                dataframe[
                    "_classification"
                ] == "resolved"
            )
            &
            (
                dataframe[
                    "_valid"
                ] == True
            )
        ]
        .copy()
        .reset_index(drop=True)
    )

    unresolved = (
        dataframe[
            (
                dataframe[
                    "_classification"
                ] == "unresolved"
            )
            &
            (
                dataframe[
                    "_valid"
                ] == True
            )
        ]
        .copy()
        .reset_index(drop=True)
    )

    return resolved, unresolved