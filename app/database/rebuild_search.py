from app.database.db import (
    get_connection,
    initialize_database,
)


SEARCH_TRIGGER_NAMES = (
    "unresolved_records_ai",
    "unresolved_records_ad",
    "unresolved_records_au",
    "product_search_after_insert",
    "product_search_after_delete",
    "product_search_after_update",
)


def recreate_search_schema():
    """
    Remove the existing FTS tables and synchronization
    triggers so they can be recreated from the current
    schema definition.

    Product records and unresolved records are preserved.
    """

    connection = get_connection()

    try:

        with connection:

            cursor = connection.cursor()

            # ----------------------------------
            # DROP OLD SEARCH TRIGGERS
            # ----------------------------------

            for trigger_name in (
                SEARCH_TRIGGER_NAMES
            ):

                cursor.execute(
                    f"""
                    DROP TRIGGER IF EXISTS
                    {trigger_name}
                    """
                )

            # ----------------------------------
            # DROP FTS VOCABULARY TABLES
            # ----------------------------------

            cursor.execute(
                """
                DROP TABLE IF EXISTS
                product_search_vocab
                """
            )

            cursor.execute(
                """
                DROP TABLE IF EXISTS
                unresolved_search_vocab
                """
            )

            # ----------------------------------
            # DROP OLD FTS TABLES
            # ----------------------------------

            cursor.execute(
                """
                DROP TABLE IF EXISTS
                product_search
                """
            )

            cursor.execute(
                """
                DROP TABLE IF EXISTS
                unresolved_search
                """
            )

    finally:

        connection.close()

    # Recreate the FTS tables and triggers using
    # the latest definitions in schema.py.
    initialize_database()


def rebuild_search_indexes():
    """
    Rebuild both FTS5 search indexes from
    product_records and unresolved_records.
    """

    connection = get_connection()

    try:

        with connection:

            cursor = connection.cursor()

            # ----------------------------------
            # RESOLVED PRODUCT SEARCH
            # ----------------------------------

            cursor.execute(
                """
                INSERT INTO product_search(
                    product_search
                )
                VALUES ('rebuild')
                """
            )

            # ----------------------------------
            # UNRESOLVED SEARCH
            # ----------------------------------

            cursor.execute(
                """
                INSERT INTO unresolved_search(
                    unresolved_search
                )
                VALUES ('rebuild')
                """
            )

    finally:

        connection.close()


if __name__ == "__main__":

    recreate_search_schema()

    rebuild_search_indexes()

    print(
        "Search schema recreated and indexes "
        "rebuilt successfully."
    )