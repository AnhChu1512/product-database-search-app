import hashlib
from pathlib import Path

from app.database.db import get_connection
from app.importer.excel_reader import read_excel_file
from app.importer.normalizer import is_missing


def generate_source_file_code(file_path):
    """
    Generate a stable internal code for a source file.

    The same file path will generate the same code.
    """

    file_path = Path(file_path).resolve()

    path_text = str(file_path).lower()

    digest = hashlib.sha1(
        path_text.encode("utf-8")
    ).hexdigest()[:12]

    return f"SRC_{digest.upper()}"


def get_or_create_source_file(
    cursor,
    file_path,
    ignore_hidden_sheets=False
):
    """
    Create or update the source_files record for
    an Excel file.

    Returns source_file_id.
    """

    file_path = Path(file_path).resolve()

    file_stats = file_path.stat()

    source_file_code = generate_source_file_code(
        file_path
    )

    cursor.execute(
        """
        INSERT INTO source_files (
            source_file_code,
            file_name,
            file_path,
            modified_time,
            file_size,
            indexed_at,
            ignore_hidden_sheets
        )
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)

        ON CONFLICT(file_path)
        DO UPDATE SET
            file_name = excluded.file_name,
            modified_time = excluded.modified_time,
            file_size = excluded.file_size,
            indexed_at = CURRENT_TIMESTAMP,
            ignore_hidden_sheets = excluded.ignore_hidden_sheets
        """,
        (
            source_file_code,
            file_path.name,
            str(file_path),
            file_stats.st_mtime,
            file_stats.st_size,
            int(ignore_hidden_sheets),
        )
    )

    cursor.execute(
        """
        SELECT source_file_id
        FROM source_files
        WHERE file_path = ?
        """,
        (str(file_path),)
    )

    source = cursor.fetchone()

    if source is None:
        raise RuntimeError(
            "Source file could not be created "
            "or retrieved from the database."
        )

    return source["source_file_id"]


def clear_existing_source_data(
    cursor,
    source_file_id
):
    """
    Remove previously imported records belonging
    to this source file.

    This allows a changed Excel file to be re-imported
    without creating duplicate/stale records.
    """

    cursor.execute(
        """
        DELETE FROM product_records
        WHERE source_file_id = ?
        """,
        (source_file_id,)
    )

    cursor.execute(
        """
        DELETE FROM unresolved_records
        WHERE source_file_id = ?
        """,
        (source_file_id,)
    )


def get_or_create_product(
    cursor,
    product_code
):
    """
    Return the product_id for a product code.

    Create the product if it does not already exist.
    """

    cursor.execute(
        """
        INSERT OR IGNORE INTO products (
            product_code
        )
        VALUES (?)
        """,
        (product_code,)
    )

    cursor.execute(
        """
        SELECT product_id
        FROM products
        WHERE product_code = ?
        """,
        (product_code,)
    )

    product = cursor.fetchone()

    if product is None:
        raise RuntimeError(
            f"Could not create or retrieve product: "
            f"{product_code}"
        )

    return product["product_id"]


def get_excel_row_number(row):
    """
    Safely convert _excel_row to a normal Python integer.
    """

    value = row.get("_excel_row")

    if value is None:
        return None

    try:
        return int(value)

    except (TypeError, ValueError):
        return None


def insert_resolved_record(
    cursor,
    source_file_id,
    sheet_name,
    row
):
    """
    Insert a row that has a known product code.
    """

    product_code = row.get(
        "product_code"
    )

    if is_missing(product_code):
        raise ValueError(
            "Resolved record has no product code."
        )

    product_id = get_or_create_product(
        cursor,
        product_code
    )

    cursor.execute(
        """
        INSERT INTO product_records (
            product_id,
            source_file_id,
            sheet_name,
            row_number,

            name,
            description,

            part_number,
            oem,
            unit,
            supplier,

            price,
            currency,
            origin
        )

        VALUES (
            ?, ?, ?, ?,
            ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?
        )
        """,
        (
            product_id,
            source_file_id,
            sheet_name,
            get_excel_row_number(row),

            db_value(
                row.get("name")
            ),

            db_value(
                row.get("description")
            ),

            db_value(
                row.get("part_number")
            ),

            db_value(
                row.get("oem")
            ),

            db_value(
                row.get("unit")
            ),

            db_value(
                row.get("supplier")
            ),

            db_value(
                row.get("price")
            ),

            db_value(
                row.get("currency")
            ),

            db_value(
                row.get("origin")
            ),
        )
    )


def insert_unresolved_record(
    cursor,
    source_file_id,
    sheet_name,
    row
):
    """
    Insert a useful row whose product code is unknown.
    """

    cursor.execute(
        """
        INSERT INTO unresolved_records (
            source_file_id,
            sheet_name,
            row_number,

            name,
            description,

            part_number,
            oem,
            unit,
            supplier,

            price,
            currency,
            origin
        )

        VALUES (
            ?, ?, ?,
            ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?
        )
        """,
        (
            source_file_id,
            sheet_name,
            get_excel_row_number(row),

            db_value(
                row.get("name")
            ),

            db_value(
                row.get("description")
            ),

            db_value(
                row.get("part_number")
            ),

            db_value(
                row.get("oem")
            ),

            db_value(
                row.get("unit")
            ),

            db_value(
                row.get("supplier")
            ),

            db_value(
                row.get("price")
            ),

            db_value(
                row.get("currency")
            ),

            db_value(
                row.get("origin")
            ),
        )
    )   


def remove_orphan_products(cursor):
    """
    Remove products that no longer have any source records.

    This matters when a file is re-imported after products
    have been removed from that Excel file.
    """

    cursor.execute(
        """
        DELETE FROM products
        WHERE NOT EXISTS (
            SELECT 1
            FROM product_records
            WHERE product_records.product_id =
                  products.product_id
        )
        """
    )


def import_excel_file_to_database(
    file_path,
    ignore_hidden_sheets=False
):
    """
    Import one Excel workbook into SQLite.

    The Excel file is parsed first.

    If database insertion later fails, the transaction
    is rolled back so the database is not left half-updated.

    Returns an import summary.
    """

    file_path = Path(file_path).resolve()

    # --------------------------------------------------
    # PARSE EXCEL BEFORE TOUCHING DATABASE
    # --------------------------------------------------

    tables = read_excel_file(
        file_path,
        ignore_hidden_sheets=ignore_hidden_sheets
    )

    if not tables:

        connection = get_connection()

        try:

            with connection:

                cursor = connection.cursor()

                # Record/update the source file even though
                # no usable product table was found.
                source_file_id = (
                    get_or_create_source_file(
                        cursor,
                        file_path,
                        ignore_hidden_sheets=ignore_hidden_sheets
                    )
                )

                # If this file was successfully indexed in
                # the past, remove its old records because
                # they are no longer present in a recognized
                # product table.
                clear_existing_source_data(
                    cursor,
                    source_file_id
                )

                # Remove product identities that no longer
                # have any remaining source records.
                remove_orphan_products(
                    cursor
                )

        finally:

            connection.close()

        return {
            "file": str(file_path),
            "tables_found": 0,
            "rows_processed": 0,
            "resolved_imported": 0,
            "unresolved_imported": 0,
            "invalid_skipped": 0,
            "warnings": 1,
            "sample_product_code": None,
            "unknown_columns": {},
        }

    summary = {
        "file": str(file_path),
        "tables_found": len(tables),
        "rows_processed": 0,
        "resolved_imported": 0,
        "unresolved_imported": 0,
        "invalid_skipped": 0,
        "warnings": 0,
        "sample_product_code": None,
        "unknown_columns": {},
    }

    connection = get_connection()

    try:

        # A transaction means either the entire import
        # succeeds or the database rolls back.
        with connection:

            cursor = connection.cursor()

            source_file_id = (
                get_or_create_source_file(
                    cursor,
                    file_path,
                    ignore_hidden_sheets=ignore_hidden_sheets
                )
            )

            # Replace any previous import of this file.
            clear_existing_source_data(
                cursor,
                source_file_id
            )

            # ------------------------------------------
            # IMPORT EACH RECOGNIZED TABLE
            # ------------------------------------------

            for table in tables:

                data = table["data"]
                metadata = table["metadata"]

                sheet_name = metadata[
                    "sheet_name"
                ]

                summary[
                    "unknown_columns"
                ][sheet_name] = metadata.get(
                    "unknown_columns",
                    []
                )

                for _, pandas_row in (
                    data.iterrows()
                ):

                    row = pandas_row.to_dict()

                    summary[
                        "rows_processed"
                    ] += 1

                    warnings = row.get(
                        "_warnings",
                        []
                    )

                    if isinstance(
                        warnings,
                        list
                    ):
                        summary[
                            "warnings"
                        ] += len(warnings)

                    is_valid = row.get(
                        "_valid",
                        False
                    )

                    classification = row.get(
                        "_classification"
                    )

                    # ------------------------------
                    # INVALID / IGNORED
                    # ------------------------------

                    if not is_valid:

                        summary[
                            "invalid_skipped"
                        ] += 1

                        continue

                    # ------------------------------
                    # RESOLVED
                    # ------------------------------

                    if classification == "resolved":

                        insert_resolved_record(
                            cursor,
                            source_file_id,
                            sheet_name,
                            row
                        )

                        summary[
                            "resolved_imported"
                        ] += 1

                        if (
                            summary[
                                "sample_product_code"
                            ]
                            is None
                        ):
                            summary[
                                "sample_product_code"
                            ] = row.get(
                                "product_code"
                            )

                    # ------------------------------
                    # UNRESOLVED
                    # ------------------------------

                    elif (
                        classification
                        == "unresolved"
                    ):

                        insert_unresolved_record(
                            cursor,
                            source_file_id,
                            sheet_name,
                            row
                        )

                        summary[
                            "unresolved_imported"
                        ] += 1

                    else:

                        summary[
                            "invalid_skipped"
                        ] += 1

            # Remove products that disappeared when
            # an existing file was refreshed.
            remove_orphan_products(
                cursor
            )

    finally:

        connection.close()

    return summary

def db_value(value):
    """
    Convert pandas/Excel missing values to None
    before inserting into SQLite.
    """

    if is_missing(value):
        return None

    return value