from pathlib import Path
import re

import xlrd
from openpyxl import Workbook


# Old Microsoft OLE / BIFF workbook signature.
OLE_XLS_SIGNATURE = (
    b"\xD0\xCF\x11\xE0"
    b"\xA1\xB1\x1A\xE1"
)


# Characters Excel may tolerate in old files
# but XML-based XLSX files cannot contain.
ILLEGAL_XML_CHARACTERS = re.compile(
    r"[\x00-\x08\x0B\x0C\x0E-\x1F]"
)


def is_legacy_xls_binary(
    file_path
):
    """
    Return True when a file is actually an old
    OLE/BIFF Excel workbook, regardless of its
    filename extension.

    This catches files named .xlsx whose actual
    contents are old .xls files.
    """

    file_path = Path(
        file_path
    )

    if not file_path.exists():
        return False

    try:

        with file_path.open(
            "rb"
        ) as file:

            signature = file.read(
                len(
                    OLE_XLS_SIGNATURE
                )
            )

    except OSError:
        return False

    return (
        signature
        == OLE_XLS_SIGNATURE
    )


def clean_text_for_xlsx(
    value
):
    """
    Remove control characters that cannot be
    stored in XLSX XML.
    """

    if not isinstance(
        value,
        str
    ):
        return value

    return ILLEGAL_XML_CHARACTERS.sub(
        "",
        value
    )


def convert_xlrd_cell_value(
    cell,
    workbook
):
    """
    Convert an xlrd cell into a value that
    openpyxl can safely write.
    """

    if cell.ctype in (
        xlrd.XL_CELL_EMPTY,
        xlrd.XL_CELL_BLANK,
    ):
        return None

    if cell.ctype == xlrd.XL_CELL_TEXT:

        return clean_text_for_xlsx(
            cell.value
        )

    if cell.ctype == xlrd.XL_CELL_NUMBER:

        value = cell.value

        # Keep integer-looking values as integers.
        if (
            isinstance(value, float)
            and value.is_integer()
        ):
            return int(value)

        return value

    if cell.ctype == xlrd.XL_CELL_DATE:

        try:

            return xlrd.xldate_as_datetime(
                cell.value,
                workbook.datemode
            )

        except Exception:

            # Preserve the original numeric value
            # rather than throwing away the row.
            return cell.value

    if cell.ctype == xlrd.XL_CELL_BOOLEAN:

        return bool(
            cell.value
        )

    if cell.ctype == xlrd.XL_CELL_ERROR:

        return xlrd.error_text_from_code.get(
            cell.value,
            f"#ERROR_{cell.value}"
        )

    return clean_text_for_xlsx(
        cell.value
    )


def convert_legacy_xls_to_xlsx(
    source_path,
    output_path
):
    """
    Read an old BIFF/XLS workbook using xlrd and
    create a temporary XLSX containing its values.

    The source file is never modified.
    """

    source_path = Path(
        source_path
    ).resolve()

    output_path = Path(
        output_path
    ).resolve()

    # Reading bytes rather than relying on the
    # filename extension is important because some
    # source files are old XLS files named .xlsx.
    raw_bytes = source_path.read_bytes()

    legacy_book = xlrd.open_workbook(
        file_contents=raw_bytes,
        on_demand=True,
    )

    converted_book = Workbook()

    # Remove openpyxl's automatic blank worksheet.
    default_sheet = converted_book.active
    converted_book.remove(
        default_sheet
    )

    created_sheets = []

    try:

        for sheet_index in range(
            legacy_book.nsheets
        ):

            legacy_sheet = (
                legacy_book.sheet_by_index(
                    sheet_index
                )
            )

            new_sheet = (
                converted_book.create_sheet(
                    title=legacy_sheet.name
                )
            )

            created_sheets.append(
                new_sheet
            )

            # xlrd generally uses:
            # 0 = visible
            # 1 = hidden
            # 2 = very hidden
            visibility = getattr(
                legacy_sheet,
                "visibility",
                0
            )

            if visibility == 1:

                new_sheet.sheet_state = (
                    "hidden"
                )

            elif visibility == 2:

                new_sheet.sheet_state = (
                    "veryHidden"
                )

            # Copy cell values.
            for row_index in range(
                legacy_sheet.nrows
            ):

                for column_index in range(
                    legacy_sheet.ncols
                ):

                    legacy_cell = (
                        legacy_sheet.cell(
                            row_index,
                            column_index
                        )
                    )

                    value = (
                        convert_xlrd_cell_value(
                            legacy_cell,
                            legacy_book
                        )
                    )

                    if value is None:
                        continue

                    new_sheet.cell(
                        row=row_index + 1,
                        column=column_index + 1,
                        value=value,
                    )

        if not created_sheets:

            # Extremely unusual, but openpyxl
            # cannot save a workbook with zero sheets.
            converted_book.create_sheet(
                title="Sheet1"
            )

        # XLSX requires at least one visible sheet.
        if not any(
            sheet.sheet_state == "visible"
            for sheet
            in converted_book.worksheets
        ):

            converted_book.worksheets[
                0
            ].sheet_state = "visible"

        converted_book.save(
            output_path
        )

    finally:

        legacy_book.release_resources()