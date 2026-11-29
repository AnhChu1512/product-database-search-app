import sqlite3

from app.database.db import get_connection


def run_test():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # -------------------------------------------------
        # Create/find fake source file
        # -------------------------------------------------

        cursor.execute(
            """
            INSERT OR IGNORE INTO source_files (
                source_file_code,
                file_name,
                file_path
            )
            VALUES (?, ?, ?)
            """,
            (
                "UNRESOLVED_TEST_SOURCE",
                "description_only.xlsx",
                r"D:\Example\description_only.xlsx"
            )
        )

        cursor.execute(
            """
            SELECT source_file_id
            FROM source_files
            WHERE file_path = ?
            """,
            (
                r"D:\Example\description_only.xlsx",
            )
        )

        source = cursor.fetchone()

        source_file_id = source[
            "source_file_id"
        ]

        # -------------------------------------------------
        # Insert description-only record
        # -------------------------------------------------

        cursor.execute(
            """
            INSERT OR IGNORE INTO unresolved_records (
                source_file_id,
                sheet_name,
                row_number,
                name,
                description,
                price,
                currency,
                origin
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_file_id,
                "Products",
                5,
                None,
                "Carbon steel industrial pipe, 3 inch",
                125.0,
                "EUR",
                "Germany"
            )
        )

        connection.commit()

        # -------------------------------------------------
        # Read it back
        # -------------------------------------------------

        cursor.execute(
            """
            SELECT
                u.unresolved_id,
                u.name,
                u.description,
                u.price,
                u.currency,
                u.origin,
                u.sheet_name,
                u.row_number,

                s.source_file_code,
                s.file_name

            FROM unresolved_records AS u

            JOIN source_files AS s
                ON s.source_file_id =
                   u.source_file_id

            WHERE s.source_file_code = ?
            """,
            ("UNRESOLVED_TEST_SOURCE",)
        )

        rows = cursor.fetchall()

        print("\nUNRESOLVED RECORDS")
        print("=" * 60)

        for row in rows:
            print(dict(row))

        print(
            f"\nTotal unresolved records: "
            f"{len(rows)}"
        )

        # -------------------------------------------------
        # Duplicate protection test
        # -------------------------------------------------

        print("\nDUPLICATE TEST")
        print("=" * 60)

        try:

            cursor.execute(
                """
                INSERT INTO unresolved_records (
                    source_file_id,
                    sheet_name,
                    row_number,
                    description
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    source_file_id,
                    "Products",
                    5,
                    "Same Excel row again"
                )
            )

            connection.commit()

            print(
                "ERROR: Duplicate was inserted."
            )

        except sqlite3.IntegrityError as error:

            connection.rollback()

            print(
                "SUCCESS: Duplicate unresolved "
                "row was blocked."
            )

            print(
                f"SQLite message: {error}"
            )

    finally:

        connection.close()


if __name__ == "__main__":
    run_test()