from rapidfuzz import (
    fuzz,
    process,
)

from app.database.db import get_connection


FUZZY_MAX_ALTERNATIVES = 3

FUZZY_THRESHOLD_SHORT = 90
FUZZY_THRESHOLD_MEDIUM = 85
FUZZY_THRESHOLD_LONG = 82


FUZZY_VOCAB_TABLES = {
    "product_search_vocab",
    "unresolved_search_vocab",
}

def tokenize_search_term(search_term):
    """
    Convert normal user input into unique search tokens.

    Examples:

        "SKF bearing"
        -> ["SKF", "bearing"]

        "SKF   SKF bearing"
        -> ["SKF", "bearing"]

    Token order is preserved, but duplicate tokens
    are removed case-insensitively.
    """

    search_term = (
        str(search_term)
        .strip()
    )

    if not search_term:
        return []

    # Quotation marks have special meaning in
    # SQLite FTS5 syntax. Treat them as separators
    # rather than allowing raw FTS syntax through.
    search_term = search_term.replace(
        '"',
        ' '
    )

    raw_tokens = (
        search_term.split()
    )

    tokens = []
    seen = set()

    for raw_token in raw_tokens:

        token = raw_token.strip()

        if not token:
            continue

        comparison_key = (
            token.casefold()
        )

        if comparison_key in seen:
            continue

        seen.add(
            comparison_key
        )

        tokens.append(
            token
        )

    return tokens

def get_fuzzy_threshold(token):
    """
    Return the minimum RapidFuzz score required
    for one token.

    Very short tokens are not fuzzy matched.
    """

    token = (
        str(token)
        .strip()
    )

    length = len(token)

    if length <= 3:
        return None

    if length <= 5:
        return FUZZY_THRESHOLD_SHORT

    if length <= 8:
        return FUZZY_THRESHOLD_MEDIUM

    return FUZZY_THRESHOLD_LONG

def is_fuzzy_eligible(token):
    """
    Return True if a token is suitable
    for fuzzy correction.

    Tokens containing digits are excluded to
    avoid fuzzy matching technical identifiers.
    """

    token = (
        str(token)
        .strip()
    )

    if (
        get_fuzzy_threshold(token)
        is None
    ):
        return False

    if any(
        character.isdigit()
        for character in token
    ):
        return False

    letter_count = sum(
        character.isalpha()
        for character in token
    )

    return letter_count >= 4

def load_fts_vocabulary(
    vocabulary_table
):
    """
    Load the real searchable terms currently
    known by an FTS5 index.
    """

    if (
        vocabulary_table
        not in FUZZY_VOCAB_TABLES
    ):
        raise ValueError(
            "Invalid FTS vocabulary table."
        )

    connection = get_connection()

    try:

        rows = connection.execute(
            f"""
            SELECT term
            FROM {vocabulary_table}
            """
        ).fetchall()

        return [
            str(row["term"]).casefold()
            for row in rows
            if row["term"]
        ]

    finally:

        connection.close()

def find_fuzzy_alternatives(
    token,
    vocabulary
):
    """
    Find likely vocabulary terms for a
    misspelled search token.

    If the token is already a valid FTS prefix,
    no fuzzy alternatives are added.
    """

    if not is_fuzzy_eligible(
        token
    ):
        return []

    normalized_token = (
        token.casefold()
    )

    # If this is already a valid prefix,
    # normal FTS prefix search can handle it.
    if any(
        vocabulary_term.startswith(
            normalized_token
        )
        for vocabulary_term
        in vocabulary
    ):
        return []

    threshold = (
        get_fuzzy_threshold(
            token
        )
    )

    matches = process.extract(
        normalized_token,
        vocabulary,
        scorer=fuzz.ratio,
        limit=FUZZY_MAX_ALTERNATIVES,
        score_cutoff=threshold,
    )

    alternatives = []

    for (
        matched_term,
        score,
        index,
    ) in matches:

        if (
            matched_term
            == normalized_token
        ):
            continue

        alternatives.append(
            matched_term
        )

    return alternatives

def prepare_fuzzy_fts_query(
    search_term,
    vocabulary
):
    """
    Build an FTS5 AND query where misspelled
    tokens may include fuzzy alternatives.

    Example:

        LED TECNOR

    may become:

        "LED"* AND
        ("TECNOR"* OR "technor"*)
    """

    tokens = tokenize_search_term(
        search_term
    )

    if not tokens:
        return None

    groups = []

    used_fuzzy_alternative = False

    for token in tokens:

        alternatives = (
            find_fuzzy_alternatives(
                token,
                vocabulary
            )
        )

        if alternatives:

            used_fuzzy_alternative = (
                True
            )

            terms = [
                token,
                *alternatives,
            ]

            fuzzy_group = (
                " OR ".join(
                    f'"{term}"*'
                    for term in terms
                )
            )

            groups.append(
                f"({fuzzy_group})"
            )

        else:

            groups.append(
                f'"{token}"*'
            )

    # Avoid running the exact same FTS query
    # again when no fuzzy correction was found.
    if not used_fuzzy_alternative:
        return None

    return " AND ".join(
        groups
    )

def prepare_fts_query(search_term):
    """
    Convert normal user input into an FTS5 query
    where every distinct search token is required.

    Example:

        SKF bearing

    becomes:

        "SKF"* AND "bearing"*

    The prefix wildcard means partial words can still
    match longer indexed words.

    Because the FTS table contains name, description,
    OEM, supplier, and origin, different tokens may be
    found in different indexed fields of the same record.
    """

    tokens = tokenize_search_term(
        search_term
    )

    if not tokens:
        return None

    return " AND ".join(
        f'"{token}"*'
        for token in tokens
    )


def search_by_text(search_term):
    """
    Search product text and metadata across:

    - name
    - description
    - OEM
    - supplier
    - origin

    Every search token must be present somewhere
    within the same source record.
    """

    fts_query = prepare_fts_query(search_term)

    if not fts_query:
        return []

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                p.product_id,
                p.product_code,

                r.record_id,
                r.name AS display_name,
                r.description,
                r.price,
                r.currency,
                r.origin,
                r.sheet_name,
                r.row_number,

                s.source_file_id,
                s.source_file_code,
                s.file_name,
                s.file_path

            FROM product_search AS fts

            JOIN product_records AS r
                ON r.record_id = fts.rowid

            JOIN products AS p
                ON p.product_id = r.product_id

            JOIN source_files AS s
                ON s.source_file_id = r.source_file_id

            WHERE product_search MATCH ?

            ORDER BY rank
            """,
            (fts_query,)
        )

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()

def search_by_text_fuzzy(
    search_term
):
    """
    Search product text/metadata using fuzzy
    token correction as a fallback.

    Product code and part number are not
    fuzzy matched here.
    """

    vocabulary = (
        load_fts_vocabulary(
            "product_search_vocab"
        )
    )

    fts_query = (
        prepare_fuzzy_fts_query(
            search_term,
            vocabulary
        )
    )

    if not fts_query:
        return []

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                p.product_id,
                p.product_code,

                r.record_id,
                r.name AS display_name,
                r.description,
                r.price,
                r.currency,
                r.origin,
                r.sheet_name,
                r.row_number,

                s.source_file_id,
                s.source_file_code,
                s.file_name,
                s.file_path

            FROM product_search AS fts

            JOIN product_records AS r
                ON r.record_id = fts.rowid

            JOIN products AS p
                ON p.product_id = r.product_id

            JOIN source_files AS s
                ON s.source_file_id
                = r.source_file_id

            WHERE product_search MATCH ?

            ORDER BY rank
            """,
            (
                fts_query,
            )
        )

        results = []

        for row in cursor.fetchall():

            result = dict(row)

            result[
                "matched_by"
            ] = [
                "fuzzy_text"
            ]

            results.append(
                result
            )

        return results

    finally:

        connection.close()

def search_by_code(search_term):
    """
    Search for products using their product code.

    Exact matches are ranked before partial matches.

    Also returns one available product name for display.
    """

    search_term = search_term.strip()

    if not search_term:
        return []

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                p.product_id,
                p.product_code,

                (
                    SELECT r.name
                    FROM product_records AS r
                    WHERE r.product_id = p.product_id
                      AND r.name IS NOT NULL
                      AND TRIM(r.name) != ''
                    ORDER BY r.record_id
                    LIMIT 1
                ) AS display_name,

                CASE
                    WHEN LOWER(p.product_code) = LOWER(?) THEN 0
                    ELSE 1
                END AS priority

            FROM products AS p

            WHERE LOWER(p.product_code) LIKE LOWER(?)

            ORDER BY
                priority,
                p.product_code
            """,
            (
                search_term,
                f"%{search_term}%"
            )
        )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()

def search_by_part_number(
    search_term
):
    """
    Search resolved products using source-record
    part numbers.

    Exact P/N matches rank above partial P/N matches.
    """

    search_term = (
        str(search_term)
        .strip()
    )

    if not search_term:
        return []

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                p.product_id,
                p.product_code,

                COALESCE(
                    (
                        SELECT r2.name

                        FROM product_records AS r2

                        WHERE
                            r2.product_id
                            = p.product_id

                            AND r2.name
                            IS NOT NULL

                            AND TRIM(r2.name)
                            <> ''

                        ORDER BY
                            r2.record_id

                        LIMIT 1
                    ),
                    ''
                ) AS display_name,

                CASE

                    WHEN EXISTS (
                        SELECT 1

                        FROM product_records AS re

                        WHERE
                            re.product_id
                            = p.product_id

                            AND re.part_number
                            = ? COLLATE NOCASE
                    )

                    THEN 1

                    ELSE 3

                END AS priority

            FROM products AS p

            WHERE EXISTS (
                SELECT 1

                FROM product_records AS r

                WHERE
                    r.product_id
                    = p.product_id

                    AND r.part_number
                    IS NOT NULL

                    AND r.part_number
                    LIKE ? COLLATE NOCASE
            )

            ORDER BY
                priority,
                p.product_code
            """,
            (
                search_term,
                f"%{search_term}%",
            )
        )

        results = []

        for row in cursor.fetchall():

            result = dict(row)

            result[
                "matched_by"
            ] = [
                "part_number"
            ]

            results.append(
                result
            )

        return results

    finally:

        connection.close()

def search_products(
    search_term
):
    """
    1. Product/Maximo code
    2. Part number
    3. Name
    4. Description
    5. OEM
    6. Supplier
    7. Origin
    """

    search_term = (
        str(search_term)
        .strip()
    )

    if not search_term:
        return []

    code_results = search_by_code(
        search_term
    )

    part_number_results = (
        search_by_part_number(
            search_term
        )
    )

    text_results = search_by_text(
        search_term
    )

    fuzzy_text_results = []

    # Only use fuzzy text matching when the
    # normal FTS text search found nothing.
    if not text_results:

        fuzzy_text_results = (
            search_by_text_fuzzy(
                search_term
            )
        )

    # -----------------------------------------
    # NORMALIZE PRIORITIES
    # -----------------------------------------

    # Existing search_by_code() uses:
    # 0 = exact
    # 1 = partial
    #
    # Convert partial code to priority 2 so
    # exact P/N can sit between them.
    for result in code_results:

        if result.get(
            "priority"
        ) == 0:

            result[
                "priority"
            ] = 0

        else:

            result[
                "priority"
            ] = 2

    # search_by_part_number() already uses:
    #
    # 1 = exact P/N
    # 3 = partial P/N

    for result in text_results:

        result[
            "priority"
        ] = 4

    for result in fuzzy_text_results:

        result[
            "priority"
        ] = 5

    # -----------------------------------------
    # COMBINE / DEDUPLICATE PRODUCTS
    # -----------------------------------------

    combined = {}

    all_results = (
        code_results
        + part_number_results
        + text_results
        + fuzzy_text_results
    )

    for result in all_results:

        product_id = result[
            "product_id"
        ]

        if product_id not in combined:

            combined[
                product_id
            ] = dict(
                result
            )

            combined[
                product_id
            ][
                "matched_by"
            ] = list(
                result.get(
                    "matched_by",
                    []
                )
            )

            continue

        existing = combined[
            product_id
        ]

        existing[
            "priority"
        ] = min(
            existing.get(
                "priority",
                999
            ),
            result.get(
                "priority",
                999
            ),
        )

        for match_type in (
            result.get(
                "matched_by",
                []
            )
        ):

            if (
                match_type
                not in existing[
                    "matched_by"
                ]
            ):

                existing[
                    "matched_by"
                ].append(
                    match_type
                )

        if (
            not existing.get(
                "display_name"
            )
            and result.get(
                "display_name"
            )
        ):

            existing[
                "display_name"
            ] = result[
                "display_name"
            ]

    return sorted(
        combined.values(),
        key=lambda result: (
            result.get(
                "priority",
                999
            ),
            str(
                result.get(
                    "product_code",
                    ""
                )
            ),
        )
    )

def get_product_details(product_id):
    """
    Return every source record associated with one product.
    """

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                p.product_id,
                p.product_code,

                r.record_id,
                r.name,
                r.description,

                r.part_number,
                r.oem,
                r.unit,
                r.supplier,

                r.price,
                r.currency,
                r.origin,
                r.sheet_name,
                r.row_number,

                s.source_file_id,
                s.source_file_code,
                s.file_name,
                s.file_path,
                s.modified_time,
                s.indexed_at

            FROM products AS p

            LEFT JOIN product_records AS r
                ON r.product_id = p.product_id

            LEFT JOIN source_files AS s
                ON s.source_file_id = r.source_file_id

            WHERE p.product_id = ?

            ORDER BY
                s.file_name,
                r.sheet_name,
                r.row_number
            """,
            (product_id,)
        )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()

def search_unresolved_by_fuzzy_text(
    search_term,
    limit=100
):
    """
    Fuzzy fallback search for unresolved
    source records.
    """

    sql_limit = (
        -1
        if limit is None
        else limit
    )

    vocabulary = (
        load_fts_vocabulary(
            "unresolved_search_vocab"
        )
    )

    fts_query = (
        prepare_fuzzy_fts_query(
            search_term,
            vocabulary
        )
    )

    if not fts_query:
        return []

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                u.unresolved_id,
                u.name,
                u.description,

                u.part_number,
                u.oem,
                u.unit,
                u.supplier,

                u.price,
                u.currency,
                u.origin,

                u.sheet_name,
                u.row_number,

                s.file_name,
                s.file_path,

                bm25(
                    unresolved_search
                ) AS search_rank

            FROM unresolved_search

            JOIN unresolved_records AS u
                ON u.unresolved_id
                = unresolved_search.rowid

            JOIN source_files AS s
                ON s.source_file_id
                = u.source_file_id

            WHERE
                unresolved_search
                MATCH ?

            ORDER BY
                search_rank

            LIMIT ?
            """,
            (
                fts_query,
                sql_limit,
            )
        )

        results = []

        for row in cursor.fetchall():

            result = dict(row)

            result[
                "priority"
            ] = 3

            result[
                "matched_by"
            ] = [
                "fuzzy_text"
            ]

            results.append(
                result
            )

        return results

    finally:

        connection.close()

def search_unresolved_records(
    search_term,
    limit=100
):
    """
    Search unresolved source records by:

    - part number
    - name
    - description
    - OEM
    - supplier
    - origin

    Part-number matches rank before text matches.
    """

    search_term = (
        str(search_term)
        .strip()
    )

    if not search_term:
        return []

    sql_limit = (
        -1
        if limit is None
        else limit
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        combined = {}

        # =====================================
        # PART NUMBER SEARCH
        # =====================================

        cursor.execute(
            """
            SELECT
                u.unresolved_id,
                u.name,
                u.description,

                u.part_number,
                u.oem,
                u.unit,
                u.supplier,

                u.price,
                u.currency,
                u.origin,

                u.sheet_name,
                u.row_number,

                s.file_name,
                s.file_path,

                CASE

                    WHEN u.part_number
                         = ? COLLATE NOCASE

                    THEN 0

                    ELSE 1

                END AS priority

            FROM unresolved_records AS u

            JOIN source_files AS s
                ON s.source_file_id
                = u.source_file_id

            WHERE
                u.part_number
                IS NOT NULL

                AND u.part_number
                LIKE ? COLLATE NOCASE

            ORDER BY priority

            LIMIT ?
            """,
            (
                search_term,
                f"%{search_term}%",
                sql_limit,
            )
        )

        for row in cursor.fetchall():

            result = dict(row)

            result[
                "matched_by"
            ] = [
                "part_number"
            ]

            combined[
                result[
                    "unresolved_id"
                ]
            ] = result

        # =====================================
        # NAME / DESCRIPTION FTS SEARCH
        # =====================================

        exact_text_found = False

        fts_query = prepare_fts_query(
            search_term
        )

        if fts_query:

            cursor.execute(
                """
                SELECT
                    u.unresolved_id,
                    u.name,
                    u.description,

                    u.part_number,
                    u.oem,
                    u.unit,
                    u.supplier,

                    u.price,
                    u.currency,
                    u.origin,

                    u.sheet_name,
                    u.row_number,

                    s.file_name,
                    s.file_path,

                    bm25(
                        unresolved_search
                    ) AS search_rank

                FROM unresolved_search

                JOIN unresolved_records AS u
                    ON u.unresolved_id
                    = unresolved_search.rowid

                JOIN source_files AS s
                    ON s.source_file_id
                    = u.source_file_id

                WHERE
                    unresolved_search
                    MATCH ?

                ORDER BY
                    search_rank

                LIMIT ?
                """,
                (
                    fts_query,
                    sql_limit,
                )
            )

            text_rows = (
                cursor.fetchall()
            )

            exact_text_found = bool(
                text_rows
            )

            for row in text_rows:

                result = dict(row)

                unresolved_id = (
                    result[
                        "unresolved_id"
                    ]
                )

                if unresolved_id in combined:

                    combined[
                        unresolved_id
                    ][
                        "matched_by"
                    ].append(
                        "text"
                    )

                else:

                    result[
                        "priority"
                    ] = 2

                    result[
                        "matched_by"
                    ] = [
                        "text"
                    ]

                    combined[
                        unresolved_id
                    ] = result

        # =====================================
        # FUZZY TEXT FALLBACK
        # =====================================

        if not exact_text_found:

            fuzzy_results = (
                search_unresolved_by_fuzzy_text(
                    search_term,
                    limit=limit
                )
            )

            for result in fuzzy_results:

                unresolved_id = (
                    result[
                        "unresolved_id"
                    ]
                )

                if unresolved_id in combined:

                    existing = combined[
                        unresolved_id
                    ]

                    existing[
                        "priority"
                    ] = min(
                        existing.get(
                            "priority",
                            999
                        ),
                        result.get(
                            "priority",
                            999
                        ),
                    )

                    if (
                        "fuzzy_text"
                        not in existing[
                            "matched_by"
                        ]
                    ):

                        existing[
                            "matched_by"
                        ].append(
                            "fuzzy_text"
                        )

                else:

                    combined[
                        unresolved_id
                    ] = result

        return sorted(
            combined.values(),
            key=lambda result: (
                result.get(
                    "priority",
                    999
                ),
                result.get(
                    "unresolved_id",
                    0
                ),
            )
        )[:limit]

    finally:

        connection.close()

def search_all(
    search_term,
    unresolved_limit=100
):
    """
    Search both confirmed products and
    unresolved source records.
    """

    return {
        "products": search_products(
            search_term
        ),

        "unresolved": search_unresolved_records(
            search_term,
            limit=unresolved_limit
        )
    }

def get_unresolved_record_details(
    unresolved_id
):
    """
    Return one unresolved record together with
    its source-file information.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                u.unresolved_id,
                u.name,
                u.description,

                u.part_number,
                u.oem,
                u.unit,
                u.supplier,

                u.price,
                u.currency,
                u.origin,
                u.sheet_name,
                u.row_number,

                s.file_name,
                s.file_path

            FROM unresolved_records AS u

            JOIN source_files AS s
                ON s.source_file_id
                = u.source_file_id

            WHERE u.unresolved_id = ?
            """,
            (
                unresolved_id,
            )
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return dict(row)

    finally:

        connection.close()