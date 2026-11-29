

import sys

from app.importer.header_auditor import (
    audit_folder_headers,
)


def show_progress(
    current,
    total,
    message
):
    print(
        f"[{current}/{total}] "
        f"{message}"
    )


def run_test(
    folder_path
):

    print("\n")
    print("=" * 70)
    print("FULL HEADER AUDIT")
    print("=" * 70)

    summary = audit_folder_headers(
        folder_path,
        progress_callback=show_progress
    )

    print("\n")
    print("=" * 70)
    print("AUDIT COMPLETE")
    print("=" * 70)

    print(
        f"Files found:              "
        f"{summary['files_found']}"
    )

    print(
        f"Files scanned:            "
        f"{summary['files_scanned']}"
    )

    print(
        f"Files failed:             "
        f"{summary['files_failed']}"
    )

    print(
        f"Tables found:             "
        f"{summary['tables_found']}"
    )

    print(
        f"Unique unknown headers:   "
        f"{summary['unique_unknown_headers']}"
    )

    print(
        f"Unrecognized files:       "
        f"{summary['unrecognized_files']}"
    )

    print(
        f"Unknown headers from "
        f"unrecognized files:       "
        f"{summary['unique_unrecognized_unknown_headers']}"
    )

    print(
        "\nUnknown-header report:"
    )

    print(
        summary[
            "unknown_report"
        ]
    )

    print(
        "\nUnrecognized-file report:"
    )

    print(
        summary[
            "unrecognized_report"
        ]
    )

    print(
        "\nUnrecognized-file unknown-header report:"
    )

    print(
        summary[
            "unrecognized_headers_report"
        ]
    )

if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "\nUsage:"
        )

        print(
            "python -m "
            "tests.test_header_audit "
            "\"PATH_TO_FOLDER\""
        )

        sys.exit(1)

    run_test(
        sys.argv[1]
    )