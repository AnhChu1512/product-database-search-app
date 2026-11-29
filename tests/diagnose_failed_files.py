from pathlib import Path
from tempfile import TemporaryDirectory
import re
import zipfile

import xlrd
from openpyxl import load_workbook

try:
    import olefile
except ImportError:
    olefile = None

from app.importer.excel_reader import (
    read_excel_file,
)

from app.importer.legacy_xls_fallback import (
    convert_legacy_xls_to_xlsx,
)


LOG_PATH = Path(
    r"logs\product_database.log"
)


# --------------------------------------------------
# GET LATEST FAILED FILES
# --------------------------------------------------

def get_latest_failed_files(
    number=8
):
    lines = LOG_PATH.read_text(
        encoding="utf-8",
        errors="replace",
    ).splitlines()

    marker = (
        "Failed to import file:"
    )

    paths = []

    for line in lines:

        if marker not in line:
            continue

        path_text = (
            line.split(
                marker,
                1
            )[1]
            .strip()
        )

        paths.append(
            Path(path_text)
        )

    return paths[
        -number:
    ]


# --------------------------------------------------
# FILE SIGNATURE
# --------------------------------------------------

def detect_signature(
    file_path
):
    with file_path.open(
        "rb"
    ) as file:

        first_bytes = file.read(
            8
        )

    if first_bytes.startswith(
        b"PK"
    ):
        return "ZIP_XLSX"

    if first_bytes == (
        b"\xD0\xCF\x11\xE0"
        b"\xA1\xB1\x1A\xE1"
    ):
        return "OLE"

    return "OTHER"


# --------------------------------------------------
# OLE INSPECTION
# --------------------------------------------------

def inspect_ole(
    file_path
):
    if olefile is None:

        print(
            "OLE inspection unavailable "
            "(olefile not installed)."
        )

        return

    if not olefile.isOleFile(
        file_path
    ):

        print(
            "OLEFILE: not recognized"
        )

        return

    ole = olefile.OleFileIO(
        file_path
    )

    try:

        streams = [
            "/".join(parts)
            for parts
            in ole.listdir()
        ]

        lowered = {
            stream.lower()
            for stream in streams
        }

        print(
            "OLE STREAMS:",
            streams[:20]
        )

        encrypted = (
            "encryptedpackage"
            in lowered
            or
            "encryptioninfo"
            in lowered
        )

        workbook_stream = any(
            stream.split("/")[-1].lower()
            in {
                "workbook",
                "book",
            }
            for stream
            in streams
        )

        print(
            "ENCRYPTED OFFICE:",
            encrypted
        )

        print(
            "WORKBOOK STREAM:",
            workbook_stream
        )

        if encrypted:

            print(
                "OLE CLASSIFICATION: "
                "PASSWORD-PROTECTED / "
                "ENCRYPTED OFFICE FILE"
            )

        elif workbook_stream:

            print(
                "OLE CLASSIFICATION: "
                "LEGACY EXCEL WORKBOOK"
            )

        else:

            print(
                "OLE CLASSIFICATION: "
                "OLE FILE WITHOUT A NORMAL "
                "EXCEL WORKBOOK STREAM"
            )

    finally:

        ole.close()


# --------------------------------------------------
# XLRD TEST
# --------------------------------------------------

def test_xlrd(
    file_path
):
    raw_bytes = (
        file_path.read_bytes()
    )

    for repair_mode in (
        False,
        True,
    ):

        print(
            "XLRD TEST "
            f"(ignore corruption="
            f"{repair_mode})"
        )

        try:

            workbook = (
                xlrd.open_workbook(
                    file_contents=raw_bytes,
                    on_demand=True,
                    ignore_workbook_corruption=(
                        repair_mode
                    ),
                )
            )

            print(
                "  SUCCESS"
            )

            print(
                "  SHEETS:",
                workbook.sheet_names()
            )

            workbook.release_resources()

        except Exception as error:

            print(
                "  FAILED:"
            )

            print(
                " ",
                type(error).__name__,
                ":",
                error,
            )


# --------------------------------------------------
# LEGACY CONVERSION TEST
# --------------------------------------------------

def test_legacy_conversion(
    file_path
):
    print(
        "LEGACY CONVERSION TEST:"
    )

    try:

        with TemporaryDirectory() as temp:

            converted = (
                Path(temp)
                / "converted.xlsx"
            )

            convert_legacy_xls_to_xlsx(
                file_path,
                converted
            )

            print(
                "  CONVERSION SUCCESS"
            )

            workbook = load_workbook(
                converted,
                read_only=True,
                data_only=True,
            )

            print(
                "  CONVERTED SHEETS:",
                workbook.sheetnames
            )

            workbook.close()

    except Exception as error:

        print(
            "  CONVERSION FAILED:"
        )

        print(
            " ",
            type(error).__name__,
            ":",
            error,
        )


# --------------------------------------------------
# FORCE-PARSE XLSX
# --------------------------------------------------

def test_xlsx(
    file_path
):
    print(
        "XLSX FORCE-READ TEST:"
    )

    workbook = None

    try:

        workbook = load_workbook(
            file_path,
            read_only=True,
            data_only=True,
            keep_links=False,
        )

        print(
            "  WORKBOOK OPENED"
        )

        print(
            "  SHEETS:",
            workbook.sheetnames
        )

        for worksheet in (
            workbook.worksheets
        ):

            print(
                "  Reading:",
                worksheet.title
            )

            try:

                for _ in (
                    worksheet.iter_rows(
                        values_only=True
                    )
                ):
                    pass

            except Exception as error:

                print(
                    "  FAILED ON SHEET:",
                    worksheet.title
                )

                print(
                    " ",
                    type(error).__name__,
                    ":",
                    error,
                )

                locate_bad_xlsx_value(
                    file_path,
                    error
                )

                return

        print(
            "  ALL WORKSHEETS "
            "PARSED SUCCESSFULLY"
        )

    except Exception as error:

        print(
            "  OPEN FAILED:"
        )

        print(
            " ",
            type(error).__name__,
            ":",
            error,
        )

    finally:

        if workbook is not None:
            workbook.close()


def locate_bad_xlsx_value(
    file_path,
    error
):
    error_text = str(
        error
    )

    match = re.search(
        r"base 10: '([^']+)'",
        error_text,
    )

    if not match:
        return

    bad_value = (
        match.group(1)
    )

    print(
        "  MALFORMED VALUE:",
        repr(bad_value)
    )

    target = (
        bad_value.encode(
            "utf-8",
            errors="replace",
        )
    )

    try:

        with zipfile.ZipFile(
            file_path
        ) as archive:

            for name in (
                archive.namelist()
            ):

                if not (
                    name.startswith(
                        "xl/worksheets/"
                    )
                    and name.endswith(
                        ".xml"
                    )
                ):
                    continue

                data = archive.read(
                    name
                )

                position = data.find(
                    target
                )

                if position < 0:
                    continue

                start = data.rfind(
                    b"<c",
                    0,
                    position
                )

                end = data.find(
                    b"</c>",
                    position
                )

                if end >= 0:
                    end += 4

                cell_xml = data[
                    start:end
                ]

                ref_match = re.search(
                    rb'r="([^"]+)"',
                    cell_xml,
                )

                if ref_match:

                    reference = (
                        ref_match
                        .group(1)
                        .decode(
                            "utf-8",
                            errors="replace",
                        )
                    )

                else:

                    reference = (
                        "UNKNOWN"
                    )

                print(
                    "  XML FILE:",
                    name
                )

                print(
                    "  CELL:",
                    reference
                )

                print(
                    "  RAW XML:",
                    cell_xml.decode(
                        "utf-8",
                        errors="replace",
                    )
                )

                return

    except Exception:
        pass


# --------------------------------------------------
# TEST THROUGH YOUR APP
# --------------------------------------------------

def test_app_reader(
    file_path
):
    print(
        "APP read_excel_file TEST:"
    )

    try:

        results = read_excel_file(
            file_path
        )

        print(
            "  SUCCESS"
        )

        print(
            "  TABLES:",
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
                "   ",
                metadata.get(
                    "sheet_name"
                ),
                "- rows:",
                (
                    len(dataframe)
                    if dataframe
                    is not None
                    else 0
                ),
            )

    except Exception as error:

        print(
            "  FAILED:"
        )

        print(
            " ",
            type(error).__name__,
            ":",
            error,
        )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    failed_files = (
        get_latest_failed_files(
            8
        )
    )

    print(
        "FAILED FILES FOUND:",
        len(failed_files)
    )

    for number, file_path in (
        enumerate(
            failed_files,
            start=1
        )
    ):

        print(
            "\n"
            + "=" * 100
        )

        print(
            f"FAILED FILE #{number}"
        )

        print(
            "PATH:",
            file_path
        )

        print(
            "EXISTS:",
            file_path.exists()
        )

        if not file_path.exists():
            continue

        print(
            "EXTENSION:",
            file_path.suffix
        )

        print(
            "SIZE:",
            file_path.stat().st_size
        )

        signature = detect_signature(
            file_path
        )

        print(
            "SIGNATURE:",
            signature
        )

        if signature == "OLE":

            inspect_ole(
                file_path
            )

            test_xlrd(
                file_path
            )

            test_legacy_conversion(
                file_path
            )

        elif signature == "ZIP_XLSX":

            test_xlsx(
                file_path
            )

        else:

            print(
                "UNKNOWN FILE FORMAT"
            )

        test_app_reader(
            file_path
        )


if __name__ == "__main__":
    main()
    