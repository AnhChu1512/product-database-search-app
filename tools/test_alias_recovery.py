from app.database.db import get_connection

from app.importer.excel_reader import (
    read_excel_file,
)

from app.importer.folder_indexer import (
    find_excel_files,
    get_failed_files,
    normalize_path_key,
)

from app.utils.settings import (
    get_source_folder,
)


def get_current_zero_contribution_files():
    """
    Return current source-folder files that have
    zero resolved and zero unresolved database rows.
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
        normalize_path_key(path): path

        for path in current_files
    }

    failed_files = get_failed_files()

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                s.file_path,
                s.ignore_hidden_sheets

            FROM source_files AS s

            WHERE NOT EXISTS (
                SELECT 1
                FROM product_records AS p
                WHERE p.source_file_id
                    = s.source_file_id
            )

            AND NOT EXISTS (
                SELECT 1
                FROM unresolved_records AS u
                WHERE u.source_file_id
                    = s.source_file_id
            )
            """
        ).fetchall()

    finally:

        connection.close()

    results = []

    for row in rows:

        key = normalize_path_key(
            row["file_path"]
        )

        current_path = current_by_key.get(
            key
        )

        if current_path is None:
            continue

        if key in failed_files:
            continue

        results.append(
            {
                "file_path":
                    current_path,

                "ignore_hidden_sheets":
                    bool(
                        row[
                            "ignore_hidden_sheets"
                        ]
                    ),
            }
        )

    return results


def count_importable_rows(
    tables
):
    """
    Count rows that the current importer would
    classify as resolved/unresolved.
    """

    resolved = 0
    unresolved = 0
    invalid = 0

    for table in tables:

        dataframe = table.get(
            "data"
        )

        if dataframe is None:
            continue

        for _, row in dataframe.iterrows():

            classification = row.get(
                "_classification"
            )

            valid = bool(
                row.get(
                    "_valid",
                    False
                )
            )

            if not valid:

                invalid += 1
                continue

            if classification == "resolved":

                resolved += 1

            elif classification == "unresolved":

                unresolved += 1

            else:

                invalid += 1

    return (
        resolved,
        unresolved,
        invalid,
    )


def run_test():

    files = (
        get_current_zero_contribution_files()
    )

    print()
    print(
        "Currently zero-contribution files:",
        len(files)
    )
    print()

    files_recovered = 0

    total_resolved = 0
    total_unresolved = 0

    recovered_files = []

    failed = []


    for index, item in enumerate(
        files,
        start=1
    ):

        file_path = item[
            "file_path"
        ]

        print(
            f"[{index}/{len(files)}] "
            f"{file_path.name}"
        )

        try:

            tables = read_excel_file(
                file_path,
                ignore_hidden_sheets=(
                    item[
                        "ignore_hidden_sheets"
                    ]
                ),
            )

            (
                resolved,
                unresolved,
                invalid,
            ) = count_importable_rows(
                tables
            )

            usable = (
                resolved
                + unresolved
            )

            if usable > 0:

                files_recovered += 1

                total_resolved += (
                    resolved
                )

                total_unresolved += (
                    unresolved
                )

                recovered_files.append(
                    {
                        "file":
                            str(file_path),

                        "resolved":
                            resolved,

                        "unresolved":
                            unresolved,

                        "tables":
                            len(tables),
                    }
                )

                print(
                    "  RECOVERED:",
                    f"{resolved} resolved,",
                    f"{unresolved} unresolved"
                )

        except Exception as error:

            failed.append(
                (
                    str(file_path),
                    str(error),
                )
            )


    print()
    print("=" * 70)

    print(
        "FILES TESTED:",
        len(files)
    )

    print(
        "FILES NOW PRODUCING DATA:",
        files_recovered
    )

    print(
        "POTENTIAL NEW RESOLVED ROWS:",
        total_resolved
    )

    print(
        "POTENTIAL NEW UNRESOLVED ROWS:",
        total_unresolved
    )

    print(
        "AUDIT FAILURES:",
        len(failed)
    )

    print("=" * 70)

    print()
    print("RECOVERED FILES:")
    print()

    for result in sorted(
        recovered_files,
        key=lambda item: (
            item["resolved"]
            + item["unresolved"]
        ),
        reverse=True,
    ):

        print(
            result["file"]
        )

        print(
            "  Resolved:",
            result["resolved"],
            "| Unresolved:",
            result["unresolved"],
            "| Tables:",
            result["tables"],
        )


if __name__ == "__main__":

    run_test()