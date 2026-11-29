from pathlib import Path

import os

from app.database.db import get_connection
from app.importer.database_importer import (
    import_excel_file_to_database,
    remove_orphan_products,
)

from app.utils.logger import get_logger
from datetime import datetime

from app.utils.settings import (
    set_last_update,
)

from collections import defaultdict

from app.utils.audit_reports import (
    save_unknown_headers_report,
    save_unrecognized_files_report,
)

logger = get_logger()

SUPPORTED_EXTENSIONS = {
    ".xlsx",
    ".xlsm",
    ".xls",
}

FAILED_IMPORT_RETRY_VERSION = 2

def normalize_path_key(file_path):
    """
    Normalize a filesystem path for comparison.

    On Windows this also handles differences
    in path capitalization.
    """

    resolved = Path(
        file_path
    ).resolve()

    return os.path.normcase(
        os.path.normpath(
            str(resolved)
        )
    )

def find_excel_files(folder_path):
    """
    Find supported Excel files recursively inside a folder.

    Temporary Excel lock files such as ~$File.xlsx
    are ignored.
    """

    folder_path = Path(folder_path).resolve()

    if not folder_path.exists():
        raise FileNotFoundError(
            f"Source folder does not exist:\n"
            f"{folder_path}"
        )

    if not folder_path.is_dir():
        raise NotADirectoryError(
            f"Source path is not a folder:\n"
            f"{folder_path}"
        )

    files = []

    for file_path in folder_path.rglob("*"):

        if not file_path.is_file():
            continue

        if file_path.name.startswith("~$"):
            continue

        if file_path.suffix.lower() not in (
            SUPPORTED_EXTENSIONS
        ):
            continue

        files.append(
            file_path.resolve()
        )

    files.sort(
        key=lambda path: str(path).lower()
    )

    return files


def get_indexed_files():
    """
    Return all source files currently recorded
    in the SQLite database.

    Keys are normalized paths used only for
    comparison.

    Values retain the original database information.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                source_file_id,
                source_file_code,
                file_name,
                file_path,
                modified_time,
                file_size,
                indexed_at,
                ignore_hidden_sheets

            FROM source_files
            """
        )

        rows = cursor.fetchall()

        indexed_files = {}

        for row in rows:

            file_path = row["file_path"]

            # file_path is NOT NULL in our schema,
            # but keep this defensive check anyway.
            if not file_path:
                continue

            path_key = normalize_path_key(
                file_path
            )

            indexed_files[path_key] = {
                "source_file_id": row["source_file_id"],
                "source_file_code": row["source_file_code"],
                "file_name": row["file_name"],
                "file_path": file_path,
                "modified_time": row["modified_time"],
                "file_size": row["file_size"],
                "indexed_at": row["indexed_at"],
                "ignore_hidden_sheets": bool(
                    row["ignore_hidden_sheets"]
                ),
            }

        return indexed_files

    finally:

        connection.close()

def get_failed_files():
    """
    Return previously failed source files,
    keyed by normalized file path.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        rows = cursor.execute(
            """
            SELECT
                file_path,
                file_name,
                modified_time,
                file_size,
                ignore_hidden_sheets,
                retry_version,
                error_type,
                error_message,
                failed_at
            FROM failed_source_files
            """
        ).fetchall()

        failed_files = {}

        for row in rows:

            record = {
                "file_path": row[0],
                "file_name": row[1],
                "modified_time": row[2],
                "file_size": row[3],
                "ignore_hidden_sheets": row[4],
                "retry_version": row[5],
                "error_type": row[6],
                "error_message": row[7],
                "failed_at": row[8],
            }

            failed_files[
                normalize_path_key(
                    record["file_path"]
                )
            ] = record

        return failed_files

    finally:

        connection.close()


def record_failed_source_file(
    file_path,
    error,
    ignore_hidden_sheets=False,
):
    """
    Remember a source file that could not be
    imported so unchanged failures are not
    retried on every update.
    """

    file_path = Path(
        file_path
    ).resolve()

    try:
        stats = file_path.stat()
    except OSError:
        return

    connection = get_connection()

    try:

        with connection:

            connection.execute(
                """
                INSERT INTO failed_source_files (
                    file_path,
                    file_name,
                    modified_time,
                    file_size,
                    ignore_hidden_sheets,
                    retry_version,
                    error_type,
                    error_message,
                    failed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)

                ON CONFLICT(file_path)
                DO UPDATE SET
                    file_name = excluded.file_name,
                    modified_time = excluded.modified_time,
                    file_size = excluded.file_size,
                    ignore_hidden_sheets =
                        excluded.ignore_hidden_sheets,
                    retry_version =
                        excluded.retry_version,
                    error_type =
                        excluded.error_type,
                    error_message =
                        excluded.error_message,
                    failed_at =
                        CURRENT_TIMESTAMP
                """,
                (
                    str(file_path),
                    file_path.name,
                    stats.st_mtime,
                    stats.st_size,
                    int(
                        bool(
                            ignore_hidden_sheets
                        )
                    ),
                    FAILED_IMPORT_RETRY_VERSION,
                    type(error).__name__,
                    str(error),
                ),
            )

    finally:

        connection.close()


def remove_failed_source_file(
    file_path
):
    """
    Remove a failure record after the source
    successfully imports or disappears.
    """

    file_path = Path(
        file_path
    ).resolve()

    connection = get_connection()

    try:

        with connection:

            connection.execute(
                """
                DELETE FROM failed_source_files
                WHERE file_path = ?
                """,
                (
                    str(file_path),
                ),
            )

    finally:

        connection.close()

def file_has_changed(
    file_path,
    indexed_record
):
    """
    Compare current filesystem metadata with the metadata
    stored during the previous import.

    Returns True if the file should be re-imported.
    """

    stats = file_path.stat()

    old_modified = indexed_record.get(
        "modified_time"
    )

    old_size = indexed_record.get(
        "file_size"
    )

    if old_modified is None:
        return True

    if old_size is None:
        return True

    # File modification timestamps are floats.
    # Small precision differences can happen, so do not
    # require exact binary equality.
    modified_changed = (
        abs(
            float(stats.st_mtime)
            - float(old_modified)
        )
        > 0.001
    )

    size_changed = (
        int(stats.st_size)
        != int(old_size)
    )

    return (
        modified_changed
        or size_changed
    )


def classify_folder_changes(
    folder_path,
    indexed_files,
    failed_files,
    ignore_hidden_sheets=False
):
    """
    Compare the currently selected source folder
    against everything currently indexed in SQLite.

    The selected folder is the only source of truth.
    """

    folder_path = Path(
        folder_path
    ).resolve()

    current_files = find_excel_files(
        folder_path
    )

    # Current files on disk, keyed by normalized path.
    current_by_path = {
        normalize_path_key(file_path): file_path
        for file_path in current_files
    }

    new_files = []
    modified_files = []
    unchanged_files = []
    previously_failed_files = []

    # =============================================
    # CURRENT FILES
    # =============================================

    for path_key, file_path in (
        current_by_path.items()
    ):

        indexed_record = (
            indexed_files.get(
                path_key
            )
        )

        failed_record = (
            failed_files.get(
                path_key
            )
        )

        if failed_record is not None:

            failed_mode_changed = (
                bool(
                    failed_record.get(
                        "ignore_hidden_sheets",
                        False
                    )
                )
                != bool(
                    ignore_hidden_sheets
                )
            )

            failed_version_changed = (
                int(
                    failed_record.get(
                        "retry_version",
                        0
                    )
                )
                != FAILED_IMPORT_RETRY_VERSION
            )

            failed_file_changed = (
                file_has_changed(
                    file_path,
                    failed_record
                )
            )

            if not (
                failed_mode_changed
                or failed_version_changed
                or failed_file_changed
            ):

                previously_failed_files.append(
                    file_path
                )

                continue

        # -----------------------------------------
        # NEW FILE
        # -----------------------------------------

        if indexed_record is None:

            new_files.append(
                file_path
            )

            continue

        # -----------------------------------------
        # INDEXING MODE CHANGED?
        # -----------------------------------------

        index_mode_changed = (
            bool(
                indexed_record.get(
                    "ignore_hidden_sheets",
                    False
                )
            )
            != bool(
                ignore_hidden_sheets
            )
        )

        # -----------------------------------------
        # MODIFIED OR UNCHANGED?
        # -----------------------------------------

        if (
            file_has_changed(
                file_path,
                indexed_record
            )
            or index_mode_changed
        ):

            modified_files.append(
                file_path
            )

        else:

            unchanged_files.append(
                file_path
            )

    # ==========================================
    # OLD DATABASE SOURCES
    # ==========================================

    deleted_files = []

    for path_key, indexed_record in (
        indexed_files.items()
    ):

        if path_key in current_by_path:
            continue

        if not indexed_record:
            continue

        original_path = (
            indexed_record.get(
                "file_path"
            )
        )

        if not original_path:
            continue

        deleted_files.append(
            Path(original_path)
        )

    deleted_failed_files = []

    for path_key, failed_record in (
        failed_files.items()
    ):

        if path_key in current_by_path:
            continue

        original_path = (
            failed_record.get(
                "file_path"
            )
        )

        if not original_path:
            continue

        deleted_failed_files.append(
            Path(
                original_path
            )
        )

    return {
        "new": new_files,
        "modified": modified_files,
        "unchanged": unchanged_files,
        "previously_failed": (
            previously_failed_files
        ),
        "deleted": deleted_files,
        "deleted_failed": (
            deleted_failed_files
        ),
    }

def remove_deleted_source_file(
    file_path
):
    """
    Remove a source file from the database.

    Because foreign keys use ON DELETE CASCADE,
    its product_records and unresolved_records
    are removed automatically.
    """

    file_path = str(
        Path(file_path).resolve()
    )

    connection = get_connection()

    try:

        with connection:

            cursor = connection.cursor()

            cursor.execute(
                """
                DELETE FROM source_files
                WHERE file_path = ?
                """,
                (file_path,)
            )

            deleted_count = (
                cursor.rowcount
            )

            remove_orphan_products(
                cursor
            )

        return deleted_count

    finally:

        connection.close()

def update_database_from_folder(
    folder_path,
    progress_callback=None,
    ignore_hidden_sheets=False
):
    """
    Synchronize SQLite with all supported Excel files
    inside a source folder.

    New files:
        imported

    Modified files:
        re-imported

    Unchanged files:
        skipped

    Deleted files:
        removed from database
    """

    folder_path = Path(
        folder_path
    ).resolve()

    logger.info(
        f"Database update started: "
        f"{folder_path}"
    )

    indexed_files = get_indexed_files()

    failed_files = get_failed_files()

    changes = classify_folder_changes(
            folder_path,
            indexed_files,
            failed_files,
            ignore_hidden_sheets=ignore_hidden_sheets
        )

    current_file_count = (
        len(changes["new"])
        + len(changes["modified"])
        + len(changes["unchanged"])
        + len(changes["previously_failed"])
    )

    if (
        indexed_files
        and current_file_count == 0
        and changes["deleted"]
    ):
        raise RuntimeError(
            "Safety check stopped the database update.\n\n"
            "The source folder currently contains no "
            "supported Excel files, but the database "
            f"contains {len(indexed_files)} indexed "
            "source file(s).\n\n"
            "This may indicate that the source folder "
            "or NAS connection is temporarily unavailable."
        )

    for file_path in changes[
        "deleted_failed"
    ]:
        remove_failed_source_file(
            file_path
        )

    summary = {
        "folder": str(folder_path),

        "new_found": len(
            changes["new"]
        ),

        "modified_found": len(
            changes["modified"]
        ),

        "unchanged_found": len(
            changes["unchanged"]
        ),

        "deleted_found": len(
            changes["deleted"]
        ),

        "previously_failed_found": len(
            changes[
                "previously_failed"
            ]
        ),

        "files_imported": 0,
        "files_deleted": 0,
        "files_failed": 0,

        "resolved_imported": 0,
        "unresolved_imported": 0,
        "invalid_skipped": 0,

        "errors": [],

        "unknown_headers": {},
        "unrecognized_files": [],
    }

    unknown_header_data = defaultdict(
        lambda: {
            "occurrences": 0,
            "files": set(),
            "locations": [],
        }
    )

    # ==========================================
    # NEW + MODIFIED FILES
    # ==========================================

    files_to_import = (
        changes["new"]
        + changes["modified"]
    )

    # ==========================================
    # PROGRESS SETUP
    # ==========================================

    total_operations = (
        len(files_to_import)
        + len(changes["deleted"])
    )

    processed_operations = 0

    if progress_callback:

        if total_operations == 0:

            progress_callback(
                1,
                1,
                "No database changes detected."
            )

        else:

            progress_callback(
                0,
                total_operations,
                (
                    f"{total_operations} file operation(s) "
                    "to process."
                )
            )

    for file_path in files_to_import:

        if progress_callback:

            progress_callback(
                processed_operations,
                total_operations,
                f"Importing: {file_path.name}"
            )

        try:

            import_summary = (
                import_excel_file_to_database(
                    file_path,
                    ignore_hidden_sheets=ignore_hidden_sheets
                )
            )

            remove_failed_source_file(
                file_path
            )

            if import_summary.get(
                "tables_found",
                0
            ) == 0:

                summary[
                    "unrecognized_files"
                ].append(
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

            summary[
                "files_imported"
            ] += 1

            logger.info(
                f"Imported file: "
                f"{file_path}"  
            )

            summary[
                "resolved_imported"
            ] += import_summary[
                "resolved_imported"
            ]

            summary[
                "unresolved_imported"
            ] += import_summary[
                "unresolved_imported"
            ]

            summary[
                "invalid_skipped"
            ] += import_summary[
                "invalid_skipped"
            ]

            # ==========================================
            # COLLECT UNKNOWN HEADERS
            # ==========================================

            unknown_columns = import_summary.get(
                "unknown_columns",
                {}
            )

            for sheet_name, columns in (
                unknown_columns.items()
            ):

                for column_name in columns:

                    if not column_name:
                        continue

                    header = str(
                        column_name
                    ).strip()

                    if not header:
                        continue

                    data = unknown_header_data[
                        header
                    ]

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
                        )
                    )

        except Exception as error:

            record_failed_source_file(
                file_path,
                error,
                ignore_hidden_sheets=(
                    ignore_hidden_sheets
                ),
            )

            summary[
                "files_failed"
            ] += 1

            summary[
                "errors"
            ].append(
                {
                    "file": str(file_path),
                    "error": str(error),
                }
            )

            logger.exception(
                f"Failed to import file: "
                f"{file_path}"
            )

            summary[
                "unrecognized_files"
            ].append(
                {
                    "file": str(
                        file_path
                    ),

                    "reason": (
                        f"Import failed: {error}"
                    ),
                }
            )

        processed_operations += 1

        if progress_callback:

            progress_callback(
                processed_operations,
                total_operations,
                f"Processed: {file_path.name}"
            )

    # ==========================================
    # DELETED FILES
    # ==========================================

    for file_path in changes[
        "deleted"
    ]:

        if progress_callback:
            progress_callback(
               processed_operations,
                total_operations,
                f"Removing: {file_path.name}"
            )

        try:

            deleted = (
                remove_deleted_source_file(
                    file_path
                )
            )

            summary[
                "files_deleted"
            ] += deleted

            logger.info(
                f"Removed deleted source: "
                f"{file_path}"
            )

        except Exception as error:

            summary[
                "files_failed"
            ] += 1

            summary[
                "errors"
            ].append(
                {
                    "file": str(file_path),
                    "error": str(error),
                }
            )

        processed_operations += 1

        if progress_callback:

            progress_callback(
                processed_operations,
                total_operations,
                f"Processed: {file_path.name}"
            )

    logger.info(
        "Database update completed. "
        f"Imported={summary['files_imported']}, "
        f"Deleted={summary['files_deleted']}, "
        f"Failed={summary['files_failed']}"
    )

    timestamp = (
        datetime.now()
        .isoformat(
            timespec="seconds"
        )
    )

    set_last_update(
        timestamp
    )

    summary[
        "last_update"
    ] = timestamp

    # ==========================================
    # BUILD UNKNOWN HEADER SUMMARY
    # ==========================================

    for header, data in unknown_header_data.items():

        summary["unknown_headers"][header] = {
            "occurrences": data["occurrences"],
            "file_count": len(data["files"]),

            "locations": data["locations"],
        }


    # ==========================================
    # SAVE AUDIT REPORT
    # ==========================================

    # ==========================================
    # RETURN UPDATE SUMMARY
    # ==========================================

    return summary
