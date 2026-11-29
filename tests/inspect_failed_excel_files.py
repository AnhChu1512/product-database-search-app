from pathlib import Path
import re
import zipfile

from openpyxl import load_workbook


LOG_PATH = Path(
    r"logs\product_database.log"
)


def identify_signature(first_bytes):
    if first_bytes.startswith(b"PK"):
        return "ZIP / normal XLSX-style file"

    if first_bytes.startswith(
        bytes.fromhex(
            "D0 CF 11 E0 A1 B1 1A E1"
        )
    ):
        return "Old Excel XLS / OLE binary file"

    lowered = first_bytes.lower()

    if b"<html" in lowered:
        return "HTML file"

    if lowered.startswith(b"<?xml"):
        return "XML file"

    return "Unknown / other format"


def get_latest_failed_files():
    text = LOG_PATH.read_text(
        encoding="utf-8",
        errors="replace",
    )

    matches = re.findall(
        r"Failed to import file:\s*(.+)",
        text,
    )

    return [
        Path(path.strip())
        for path in matches[-4:]
    ]


def inspect_file(file_path):
    print(
        "\n"
        + "=" * 90
    )

    print(
        "FILE:",
        file_path,
    )

    print(
        "EXISTS:",
        file_path.exists(),
    )

    if not file_path.exists():
        return

    print(
        "SIZE:",
        file_path.stat().st_size,
        "bytes",
    )

    with open(
        file_path,
        "rb",
    ) as file:

        first_bytes = file.read(
            32
        )

    print(
        "FIRST BYTES:",
        first_bytes.hex(" ")
    )

    print(
        "DETECTED TYPE:",
        identify_signature(
            first_bytes
        ),
    )

    print(
        "IS ZIP:",
        zipfile.is_zipfile(
            file_path
        ),
    )

    try:
        workbook = load_workbook(
            file_path,
            read_only=True,
            data_only=True,
            keep_links=False,
        )

        print(
            "OPENPYXL:",
            "SUCCESS",
        )

        print(
            "SHEETS:",
            workbook.sheetnames,
        )

        workbook.close()

    except Exception as error:

        print(
            "OPENPYXL:",
            "FAILED",
        )

        print(
            "ERROR TYPE:",
            type(error).__name__,
        )

        print(
            "ERROR:",
            error,
        )


def main():
    failed_files = (
        get_latest_failed_files()
    )

    print(
        "Failed files found:",
        len(failed_files),
    )

    for file_path in failed_files:
        inspect_file(
            file_path
        )


if __name__ == "__main__":
    main()