import sqlite3

from app.database.db import get_connection


PRODUCT_CODE = "ABC123"


def get_or_create_product(cursor, product_code):
    """
    Create the product if it does not exist,
    then return its product_id.
    """

    cursor.execute(
        """
        INSERT OR IGNORE INTO products (product_code)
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

    return cursor.fetchone()["product_id"]


def get_or_create_source(
    cursor,
    source_file_code,
    file_name,
    file_path
):
    """
    Return an existing source file if it already exists.

    Otherwise create it.

    Raises an error if the same source code is already
    associated with a different file.
    """

    # -------------------------------------------------
    # 1. Check whether this source code already exists
    # -------------------------------------------------

    cursor.execute(
        """
        SELECT
            source_file_id,
            source_file_code,
            file_name,
            file_path
        FROM source_files
        WHERE source_file_code = ?
        """,
        (source_file_code,)
    )

    existing = cursor.fetchone()

    if existing is not None:

        if existing["file_path"] != file_path:
            raise ValueError(
                f"Source code '{source_file_code}' already exists "
                f"but points to a different file.\n"
                f"Existing: {existing['file_path']}\n"
                f"Requested: {file_path}"
            )

        return existing["source_file_id"]

    # -------------------------------------------------
    # 2. Check whether this file path already exists
    # -------------------------------------------------

    cursor.execute(
        """
        SELECT
            source_file_id,
            source_file_code
        FROM source_files
        WHERE file_path = ?
        """,
        (file_path,)
    )

    existing = cursor.fetchone()

    if existing is not None:

        if existing["source_file_code"] != source_file_code:
            raise ValueError(
                f"File '{file_path}' already exists with "
                f"source code '{existing['source_file_code']}', "
                f"not '{source_file_code}'."
            )

        return existing["source_file_id"]

    # -------------------------------------------------
    # 3. Create new source
    # -------------------------------------------------

    cursor.execute(
        """
        INSERT INTO source_files (
            source_file_code,
            file_name,
            file_path
        )
        VALUES (?, ?, ?)
        """,
        (
            source_file_code,
            file_name,
            file_path
        )
    )

    return cursor.lastrowid

def add_record_if_missing(
    cursor,
    product_id,
    source_file_id,
    sheet_name,
    row_number,
    name,
    description,
    price,
    currency,
    origin
):
    """
    Add a product record.

    INSERT OR IGNORE means that if the exact source
    row already exists, SQLite will skip it.
    """

    cursor.execute(
        """
        INSERT OR IGNORE INTO product_records (
            product_id,
            source_file_id,
            sheet_name,
            row_number,
            name,
            description,
            price,
            currency,
            origin
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            product_id,
            source_file_id,
            sheet_name,
            row_number,
            name,
            description,
            price,
            currency,
            origin
        )
    )


def show_product_records(cursor, product_id):
    """
    Display all known source records for the product.
    """

    cursor.execute(
        """
        SELECT
            p.product_code,
            r.record_id,
            r.name,
            r.description,
            r.price,
            r.currency,
            r.origin,
            s.source_file_code,
            s.file_name,
            r.sheet_name,
            r.row_number

        FROM product_records AS r

        JOIN products AS p
            ON p.product_id = r.product_id

        JOIN source_files AS s
            ON s.source_file_id = r.source_file_id

        WHERE p.product_id = ?

        ORDER BY s.source_file_code
        """,
        (product_id,)
    )

    rows = cursor.fetchall()

    print("\n========================================")
    print("ALL RECORDS FOR PRODUCT")
    print("========================================")

    for row in rows:
        print(dict(row))

    print(f"\nTotal records: {len(rows)}")


def test_multiple_sources_and_duplicates():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # =====================================================
        # 1. GET / CREATE PRODUCT
        # =====================================================

        product_id = get_or_create_product(
            cursor,
            PRODUCT_CODE
        )

        print(f"Product ID: {product_id}")
        print(f"Product code: {PRODUCT_CODE}")

        # =====================================================
        # 2. SOURCE FILE A
        # =====================================================

        source_a_id = get_or_create_source(
            cursor,
            source_file_code="TEST_SOURCE_A",
            file_name="supplier_a.xlsx",
            file_path=r"D:\Example\supplier_a.xlsx"
        )

        add_record_if_missing(
            cursor=cursor,
            product_id=product_id,
            source_file_id=source_a_id,
            sheet_name="Products",
            row_number=2,
            name="Widget X",
            description="Heavy duty industrial widget",
            price=100.00,
            currency="EUR",
            origin="Germany"
        )

        # =====================================================
        # 3. SOURCE FILE B
        #    Same product, different information
        # =====================================================

        source_b_id = get_or_create_source(
            cursor,
            source_file_code="TEST_SOURCE_B",
            file_name="supplier_b.xlsx",
            file_path=r"D:\Example\supplier_b.xlsx"
        )

        add_record_if_missing(
            cursor=cursor,
            product_id=product_id,
            source_file_id=source_b_id,
            sheet_name="Products",
            row_number=8,
            name="Widget-X",
            description="Industrial heavy-duty widget",
            price=95.00,
            currency="EUR",
            origin="Vietnam"
        )

        connection.commit()

        # =====================================================
        # 4. SHOW RESULT
        # =====================================================

        show_product_records(
            cursor,
            product_id
        )

        # =====================================================
        # 5. TEST DUPLICATE PROTECTION
        # =====================================================

        print("\n========================================")
        print("DUPLICATE PROTECTION TEST")
        print("========================================")

        # Count records before duplicate attempt

        cursor.execute(
            """
            SELECT COUNT(*) AS record_count
            FROM product_records
            WHERE product_id = ?
            """,
            (product_id,)
        )

        count_before = cursor.fetchone()["record_count"]

        print(f"Records before duplicate attempt: {count_before}")

        # Try to insert the SAME source row as Source A.
        #
        # We deliberately use normal INSERT instead of
        # INSERT OR IGNORE here so SQLite proves that
        # the unique constraint is working.

        try:
            cursor.execute(
                """
                INSERT INTO product_records (
                    product_id,
                    source_file_id,
                    sheet_name,
                    row_number,
                    name,
                    description,
                    price,
                    currency,
                    origin
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    product_id,
                    source_a_id,
                    "Products",
                    2,  # SAME ROW as the original record
                    "Widget X",
                    "Heavy duty industrial widget",
                    100.00,
                    "EUR",
                    "Germany"
                )
            )

            connection.commit()

            print("ERROR: Duplicate record was inserted.")

        except sqlite3.IntegrityError as error:

            connection.rollback()

            print("SUCCESS: Duplicate was blocked.")
            print(f"SQLite message: {error}")

        # =====================================================
        # 6. VERIFY RECORD COUNT DID NOT CHANGE
        # =====================================================

        cursor.execute(
            """
            SELECT COUNT(*) AS record_count
            FROM product_records
            WHERE product_id = ?
            """,
            (product_id,)
        )

        count_after = cursor.fetchone()["record_count"]

        print(f"Records after duplicate attempt: {count_after}")

        if count_before == count_after:
            print("SUCCESS: Database contains no extra duplicate.")
        else:
            print("ERROR: Record count changed.")

        # =====================================================
        # 7. FINAL DISPLAY
        # =====================================================

        show_product_records(
            cursor,
            product_id
        )

        source_c_id = get_or_create_source(
            cursor,
            source_file_code="TEST_SOURCE_C",
            file_name="supplier_c.xlsx",
            file_path=r"D:\Example\supplier_c.xlsx"
        )

        add_record_if_missing(
            cursor=cursor,
            product_id=product_id,
            source_file_id=source_c_id,
            sheet_name="Products",
            row_number=15,
            name="Super Pressure Valve",
            description="High pressure stainless steel component",
            price=125.00,
            currency="EUR",
            origin="France"
        )

        connection.commit()

    finally:
        connection.close()

    


if __name__ == "__main__":
    test_multiple_sources_and_duplicates()

