SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);


CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,

    product_code TEXT NOT NULL UNIQUE,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE IF NOT EXISTS source_files (
    source_file_id INTEGER PRIMARY KEY AUTOINCREMENT,

    source_file_code TEXT UNIQUE,

    file_name TEXT NOT NULL,

    file_path TEXT NOT NULL UNIQUE,

    modified_time REAL,

    file_size INTEGER,

    indexed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, 

    ignore_hidden_sheets INTEGER NOT NULL DEFAULT 0
);


CREATE TABLE IF NOT EXISTS product_records (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,

    product_id INTEGER NOT NULL,

    source_file_id INTEGER NOT NULL,

    sheet_name TEXT,

    row_number INTEGER,

    name TEXT,
    description TEXT,
    part_number TEXT,
    oem TEXT,
    unit TEXT,
    supplier TEXT,
    price REAL,
    currency TEXT,
    origin TEXT,

    FOREIGN KEY (product_id)
        REFERENCES products(product_id)
        ON DELETE CASCADE,

    FOREIGN KEY (source_file_id)
        REFERENCES source_files(source_file_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS unresolved_records (
    unresolved_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file_id INTEGER NOT NULL,

    sheet_name TEXT,
    row_number INTEGER,

    name TEXT,
    description TEXT,

    part_number TEXT,
    oem TEXT,
    unit TEXT,
    supplier TEXT,

    price REAL,
    currency TEXT,
    origin TEXT,

    created_at TEXT NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY(source_file_id)
        REFERENCES source_files(source_file_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS failed_source_files (
    file_path TEXT PRIMARY KEY,
    file_name TEXT NOT NULL,
    modified_time REAL,
    file_size INTEGER,
    ignore_hidden_sheets INTEGER NOT NULL DEFAULT 0,
    retry_version INTEGER NOT NULL DEFAULT 1,
    error_type TEXT,
    error_message TEXT,
    failed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_unresolved_source
ON unresolved_records(source_file_id);

CREATE UNIQUE INDEX IF NOT EXISTS idx_unresolved_source_row
ON unresolved_records(
    source_file_id,
    sheet_name,
    row_number
);

CREATE INDEX IF NOT EXISTS idx_product_records_product
ON product_records(product_id);


CREATE INDEX IF NOT EXISTS idx_product_records_source
ON product_records(source_file_id);


CREATE INDEX IF NOT EXISTS idx_products_code
ON products(product_code);


CREATE UNIQUE INDEX IF NOT EXISTS idx_source_row
ON product_records(
    source_file_id,
    sheet_name,
    row_number
);


INSERT INTO app_meta (key, value)
VALUES ('schema_version', '7')
ON CONFLICT(key)
DO UPDATE SET value = '7';

CREATE INDEX IF NOT EXISTS
idx_product_records_part_number
ON product_records(
    part_number COLLATE NOCASE
);


CREATE INDEX IF NOT EXISTS
idx_unresolved_records_part_number
ON unresolved_records(
    part_number COLLATE NOCASE
);

-- =========================================================
-- FULL-TEXT SEARCH INDEX
-- =========================================================

CREATE VIRTUAL TABLE IF NOT EXISTS product_search
USING fts5(
    name,
    description,
    oem,
    supplier,
    origin,
    content='product_records',
    content_rowid='record_id'
);

CREATE VIRTUAL TABLE IF NOT EXISTS unresolved_search
USING fts5(
    name,
    description,
    oem,
    supplier,
    origin,
    content='unresolved_records',
    content_rowid='unresolved_id'
);

CREATE VIRTUAL TABLE IF NOT EXISTS product_search_vocab
USING fts5vocab(
    product_search,
    'row'
);

CREATE VIRTUAL TABLE IF NOT EXISTS unresolved_search_vocab
USING fts5vocab(
    unresolved_search,
    'row'
);

CREATE TRIGGER IF NOT EXISTS unresolved_records_ai
AFTER INSERT ON unresolved_records
BEGIN

    INSERT INTO unresolved_search(
        rowid,
        name,
        description,
        oem,
        supplier,
        origin
    )
    VALUES (
        new.unresolved_id,
        new.name,
        new.description,
        new.oem,
        new.supplier,
        new.origin
    );

END;

CREATE TRIGGER IF NOT EXISTS unresolved_records_ad
AFTER DELETE ON unresolved_records
BEGIN

    INSERT INTO unresolved_search(
        unresolved_search,
        rowid,
        name,
        description,
        oem,
        supplier,
        origin
    )
    VALUES (
        'delete',
        old.unresolved_id,
        old.name,
        old.description,
        old.oem,
        old.supplier,
        old.origin
    );

END;


CREATE TRIGGER IF NOT EXISTS unresolved_records_au
AFTER UPDATE ON unresolved_records
BEGIN

    INSERT INTO unresolved_search(
        unresolved_search,
        rowid,
        name,
        description,
        oem,
        supplier,
        origin
    )
    VALUES (
        'delete',
        old.unresolved_id,
        old.name,
        old.description,
        old.oem,
        old.supplier,
        old.origin
    );

    INSERT INTO unresolved_search(
        rowid,
        name,
        description,
        oem,
        supplier,
        origin
    )
    VALUES (
        new.unresolved_id,
        new.name,
        new.description,
        new.oem,
        new.supplier,
        new.origin
    );

END;


-- =========================================================
-- KEEP FTS INDEX SYNCHRONIZED
-- =========================================================

-- Add new records to the search index
CREATE TRIGGER IF NOT EXISTS product_search_after_insert
AFTER INSERT ON product_records
BEGIN

    INSERT INTO product_search (
        rowid,
        name,
        description,
        oem,
        supplier,
        origin
    )
    VALUES (
        new.record_id,
        new.name,
        new.description,
        new.oem,
        new.supplier,
        new.origin
    );

END;

-- Remove deleted records from the search index
CREATE TRIGGER IF NOT EXISTS product_search_after_delete
AFTER DELETE ON product_records
BEGIN

    INSERT INTO product_search (
        product_search,
        rowid,
        name,
        description,
        oem,
        supplier,
        origin
    )
    VALUES (
        'delete',
        old.record_id,
        old.name,
        old.description,
        old.oem,
        old.supplier,
        old.origin
    );

END;


-- Update the search index when a record changes
CREATE TRIGGER IF NOT EXISTS product_search_after_update
AFTER UPDATE ON product_records
BEGIN

    -- Remove old version
    INSERT INTO product_search (
        product_search,
        rowid,
        name,
        description,
        oem,
        supplier,
        origin
    )
    VALUES (
        'delete',
        old.record_id,
        old.name,
        old.description,
        old.oem,
        old.supplier,
        old.origin
    );

    -- Add new version
    INSERT INTO product_search (
        rowid,
        name,
        description,
        oem,
        supplier,
        origin
    )
    VALUES (
        new.record_id,
        new.name,
        new.description,
        new.oem,
        new.supplier,
        new.origin
    );

END;
"""