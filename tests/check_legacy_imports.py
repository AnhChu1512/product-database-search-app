import sqlite3


connection = sqlite3.connect(
    r"data\database\product_database.sqlite3"
)

rows = connection.execute(
    """
    SELECT
        file_name,
        file_path
    FROM source_files
    WHERE
        file_name LIKE ?
        OR file_name LIKE ?
    ORDER BY file_name
    """,
    (
        "%PCVC%",
        "%Capex Project Proposal%",
    ),
).fetchall()

print(
    "Matches:",
    len(rows)
)

for file_name, file_path in rows:
    print()
    print(
        "FILE:",
        file_name
    )
    print(
        "PATH:",
        file_path
    )

connection.close()