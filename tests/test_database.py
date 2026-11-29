from app.database.db import get_connection


def run_test():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # ----------------------------
        # Create test product
        # ----------------------------

        cursor.execute(
            """
            INSERT OR IGNORE INTO products (product_code)
            VALUES (?)
            """,
            ("ABC123",)
        )

        cursor.execute(
            """
            SELECT product_id
            FROM products
            WHERE product_code = ?
            """,
            ("ABC123",)
        )

        product = cursor.fetchone()

        product_id = product["product_id"]


        # ----------------------------
        # Create test source
        # ----------------------------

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
                "FILE001",
                "test_products.xlsx",
                r"D:\Example\test_products.xlsx"
            )
        )

        cursor.execute(
            """
            SELECT source_file_id
            FROM source_files
            WHERE file_path = ?
            """,
            (r"D:\Example\test_products.xlsx",)
        )

        source = cursor.fetchone()

        source_file_id = source["source_file_id"]


        # ----------------------------
        # Insert product information
        # ----------------------------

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
                "Products",
                2,
                "Widget X",
                "Heavy duty industrial widget",
                100.00,
                "EUR",
                "Germany"
            )
        )

        connection.commit()


        # ----------------------------
        # Read it back
        # ----------------------------

        cursor.execute(
            """
            SELECT
                p.product_code,
                r.name,
                r.description,
                r.price,
                r.currency,
                r.origin,
                s.file_name

            FROM product_records AS r

            JOIN products AS p
                ON p.product_id = r.product_id

            JOIN source_files AS s
                ON s.source_file_id = r.source_file_id

            WHERE p.product_code = ?
            """,
            ("ABC123",)
        )

        results = cursor.fetchall()

        for row in results:
            print(dict(row))

    finally:
        connection.close()


if __name__ == "__main__":
    run_test()