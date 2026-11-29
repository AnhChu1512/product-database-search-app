import re

from app.database.db import (
    get_connection,
)

from app.search.search_engine import (
    search_unresolved_records,
)


def get_sample_search_term():
    """
    Find one real unresolved row and extract
    a usable search word from it.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                unresolved_id,
                name,
                description

            FROM unresolved_records

            WHERE
                description IS NOT NULL
                OR name IS NOT NULL

            LIMIT 1
            """
        )

        row = cursor.fetchone()

    finally:

        connection.close()

    if row is None:
        return None

    text = (
        row["name"]
        or row["description"]
        or ""
    )

    words = re.findall(
        r"[A-Za-z0-9]+",
        text
    )

    for word in words:

        if len(word) >= 4:
            return word

    return None


def run_test():

    search_term = (
        get_sample_search_term()
    )

    if not search_term:

        print(
            "Could not find a suitable "
            "unresolved search term."
        )

        return

    print(
        f"\nSearching unresolved records "
        f"for: {search_term}"
    )

    results = (
        search_unresolved_records(
            search_term
        )
    )

    print(
        f"\nResults found: "
        f"{len(results)}"
    )

    for result in results[:10]:

        print("\n" + "-" * 60)

        print(
            f"Unresolved ID: "
            f"{result['unresolved_id']}"
        )

        print(
            f"Name: "
            f"{result['name']}"
        )

        print(
            f"Description: "
            f"{result['description']}"
        )

        print(
            f"Source: "
            f"{result['file_name']}"
        )

        print(
            f"Sheet: "
            f"{result['sheet_name']}"
        )

        print(
            f"Row: "
            f"{result['row_number']}"
        )


if __name__ == "__main__":
    run_test()