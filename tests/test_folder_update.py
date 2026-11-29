import sys
from pathlib import Path

from app.importer.folder_indexer import (
    classify_folder_changes,
    get_indexed_files,
    get_failed_files,
    update_database_from_folder,
)


def print_file_list(
    title,
    files
):

    print("\n")
    print(title)
    print("-" * 60)

    if not files:

        print("None")
        return

    for file_path in files:

        print(
            f"  {file_path}"
        )


def test_folder_update(
    folder_path
):

    folder_path = Path(
        folder_path
    ).resolve()

    print("\n")
    print("=" * 70)
    print("FOLDER DATABASE UPDATE TEST")
    print("=" * 70)

    print(
        f"\nSource folder:\n"
        f"{folder_path}"
    )

    # ==========================================
    # DETECT CHANGES
    # ==========================================

    changes = (
        classify_folder_changes(
            folder_path,
            get_indexed_files(),
            get_failed_files(),
            ignore_hidden_sheets=False
        )
    )

    print_file_list(
        "NEW FILES",
        changes["new"]
    )

    print_file_list(
        "MODIFIED FILES",
        changes["modified"]
    )

    print_file_list(
        "UNCHANGED FILES",
        changes["unchanged"]
    )

    print_file_list(
        "PREVIOUSLY FAILED / SKIPPED",
        changes["previously_failed"]
    )

    print_file_list(
        "DELETED FILES",
        changes["deleted"]
    )

    # ==========================================
    # UPDATE DATABASE
    # ==========================================

    print("\n")
    print("=" * 70)
    print("RUNNING UPDATE")
    print("=" * 70)

    summary = (
        update_database_from_folder(
            folder_path
        )
    )

    print(
        f"\nNew files found:       "
        f"{summary['new_found']}"
    )

    print(
        f"Modified files found:  "
        f"{summary['modified_found']}"
    )

    print(
        f"Unchanged files:       "
        f"{summary['unchanged_found']}"
    )

    print(
        f"Deleted files found:   "
        f"{summary['deleted_found']}"
    )

    print(
        f"\nFiles imported:        "
        f"{summary['files_imported']}"
    )

    print(
        f"Files deleted:         "
        f"{summary['files_deleted']}"
    )

    print(
        f"Files failed:          "
        f"{summary['files_failed']}"
    )

    print(
        f"\nResolved imported:     "
        f"{summary['resolved_imported']}"
    )

    print(
        f"Unresolved imported:   "
        f"{summary['unresolved_imported']}"
    )

    print(
        f"Invalid skipped:       "
        f"{summary['invalid_skipped']}"
    )

    # ==========================================
    # ERRORS
    # ==========================================

    if summary["errors"]:

        print("\n")
        print("=" * 70)
        print("ERRORS")
        print("=" * 70)

        for error in summary[
            "errors"
        ]:

            print(
                f"\nFile:\n"
                f"{error['file']}"
            )

            print(
                f"Error:\n"
                f"{error['error']}"
            )

    else:

        print(
            "\nUpdate completed "
            "without errors."
        )


if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "\nUsage:"
        )

        print(
            "python -m "
            "tests.test_folder_update "
            "\"PATH_TO_FOLDER\""
        )

        sys.exit(1)

    test_folder_update(
        sys.argv[1]
    )