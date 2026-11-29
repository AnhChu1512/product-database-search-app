# Product Database Search Application

A Python-based desktop application for consolidating, standardizing, and searching product information across multiple Excel files.

Built with **Python, PySide6, SQLite, and pandas**, the application transforms fragmented spreadsheet data into a centralized, searchable product database with a graphical interface designed for nontechnical users.

## Overview

Product information is often distributed across numerous Excel workbooks with inconsistent column names, different formats, duplicated products, and incomplete records.

Manually searching these files can be inefficient, particularly when the number of files and product records grows.

This project addresses that problem through an automated data-processing pipeline that:

1. Scans a selected directory for Excel workbooks.
2. Detects product tables and maps inconsistent column headers to a standardized schema.
3. Cleans, normalizes, and validates product information.
4. Stores records in a relational SQLite database.
5. Enables users to search and inspect product information through a desktop interface.
6. Synchronizes the database when source files are added, modified, or removed.

The repository contains a **portfolio edition** of the application, with generic field mappings and synthetic demonstration data.


## Application Preview

### Product Search

Search the centralized product database using product codes,
part numbers, descriptive text, and fuzzy matching.

![Product search interface](screenshots/main_search.png)

### Product Details

Inspect standardized product information and view records
associated with the same product across multiple source files.

![Product details window](screenshots/product_details.png)

### Database Import

Automatically process Excel workbooks, classify product records,
and review the results of database synchronization.

![Database import summary](screenshots/import_summary.png)


## Key Features

### Automated Excel Processing

- Supports `.xlsx`, `.xlsm`, and legacy `.xls` workbooks.
- Scans multiple worksheets and detects table headers even when they are not located in the first row.
- Supports configurable column-name aliases through `excel_formats.json`.
- Standardizes product codes, part numbers, prices, currencies, and text fields.
- Handles missing values, unrecognized columns, and inconsistent spreadsheet structures.
- Offers an option to exclude hidden worksheets.

### Centralized Product Database

- Uses SQLite to store product information and source-file metadata.
- Associates multiple source records with the same product code.
- Separates records with recognized product codes from useful records without product codes.
- Maintains references to the original workbook, worksheet, and row.
- Uses database transactions to protect individual file imports from partial insertion failures.

### Search Functionality

- Exact and partial product-code matching.
- Exact and partial part-number matching.
- Full-text search using SQLite FTS5.
- Fuzzy text matching using RapidFuzz.
- Search-result ranking and deduplication.
- Separate access to unresolved records.
- Detailed product views showing information from multiple source files.

### Incremental Database Updates

The application compares source-file metadata against previously indexed files to identify:

- New files requiring import.
- Modified files requiring reprocessing.
- Unchanged files that can be skipped.
- Deleted files whose database records require removal.
- Previously failed files eligible for retry.

Database updates run in a background Qt worker thread, allowing the interface to display progress.

### Error Handling and Diagnostics

- Tracks failed source files and import errors.
- Reports import statistics, including resolved and unresolved records.
- Provides diagnostic utilities for inspecting problematic Excel files.
- Maintains application logs and locally stored user settings.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| PySide6 | Desktop graphical interface |
| SQLite | Relational database and full-text search |
| pandas | Spreadsheet data processing |
| openpyxl | Reading modern Excel workbooks |
| xlrd | Reading legacy Excel files |
| RapidFuzz | Fuzzy text matching |

Additional supporting libraries are listed in `requirements.txt`.

## Project Architecture

```text
app/
├── database/       # SQLite connections, schema, and search-index maintenance
├── importer/       # Excel reading, header mapping, normalization, validation
├── resources/      # Generic field-mapping configuration
├── search/         # Exact, partial, full-text, and fuzzy search
├── services/       # Database-update orchestration
├── ui/             # PySide6 windows and background worker
├── utils/          # Settings, paths, logging, and utilities
└── main.py         # Application entry point

sample_data/         # Synthetic Excel workbooks and documentation
tests/               # Test scripts and diagnostics
tools/               # Additional auditing and analysis utilities
requirements.txt     # Python dependencies
```

### Data Processing Workflow

```text
Excel Workbooks
      |
      v
File Discovery and Change Detection
      |
      v
Worksheet and Header Detection
      |
      v
Column Alias Mapping
      |
      v
Data Normalization and Validation
      |
      v
Resolved / Unresolved Classification
      |
      v
SQLite Database + FTS5 Search Index
      |
      v
PySide6 Search Interface
```

## Getting Started

### Requirements

- Windows operating system
- Python and pip
- Git (optional, for cloning the repository)

The application currently uses Windows-specific local application data paths.

### 1. Clone the Repository

```bash
git clone https://github.com/AnhChu1512/product-database-search-app.git
cd product-database-search-app
```

Alternatively, download the source code as a ZIP file from GitHub and extract it.

### 2. Create a Virtual Environment

In PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Launch the Application

From the project root directory:

```powershell
python -m app.main
```

The application initializes its SQLite database when launched.

### 5. Import the Demonstration Dataset

1. Open the application.
2. Select the repository's `sample_data` folder as the source directory.
3. Start a database update.
4. Review the import summary.
5. Use the search interface to explore the imported products.

**Important:** The selected source folder is treated as the authoritative source during synchronization. For demonstrations, use a fresh application database rather than an existing database containing important records.

## Synthetic Demonstration Data

The `sample_data/` directory contains five Excel workbooks with approximately **4,870 synthetic product-like rows**.

| Workbook | Approx. rows | Main scenarios |
|---|---:|---|
| `01_general_catalog.xlsx` | 1,200 | General import, missing values, mixed prices |
| `02_alias_variations_multisheet.xlsx` | 1,040 | Column aliases, multiple sheets, varied header positions |
| `03_large_mixed_formats.xlsx` | 1,550 | Larger imports, reordered columns, mixed identifiers |
| `04_unresolved_and_noise.xlsx` | 660 | Unresolved records and irrelevant worksheets |
| `05_edge_cases.xlsx` | 420 | Duplicate mappings, invalid values, repeated headers |

The dataset is designed to exercise representative data-processing behaviors, including intentional edge cases that may expose implementation limitations.

All records are synthetic and generated by AI. No original employer source data is included.

For detailed descriptions and expected behaviors, see **[Sample Data Documentation](sample_data/README.md)**.

## Field Mapping Configuration

The application uses `app/resources/excel_formats.json` to map different spreadsheet column headers to standardized database fields.

For example:

```json
{
  "product_code": {
    "required": false,
    "aliases": [
      "product code",
      "item code",
      "sku",
      "material code"
    ]
  }
}
```

The portfolio configuration covers ten standardized fields, including product codes, names, descriptions, part numbers, manufacturers, suppliers, prices, currencies, units, and origins.

Each field has four generic aliases. The mappings can be extended to accommodate additional spreadsheet formats without changing the core import logic.

## Testing and Development Status

The repository includes test scripts and diagnostic utilities covering spreadsheet processing, database operations, search behavior, and file updates.

Some scripts are intended for manual diagnostics rather than fully automated regression testing.

The synthetic demonstration dataset does not cover every possible input or failure scenario. Specialized cases, such as corrupted workbooks, encrypted files, and interrupted network synchronization, require additional testing.



### Current Limitations

- The application is currently designed for Windows.
- The local SQLite database is not a shared multi-user database server.
- The system depends on recognizable headers to identify product tables.
- Some uncommon spreadsheet formats may require additional aliases or handling.
- Incremental synchronization relies on source-file metadata.
- Large imports and broad searches may benefit from further performance optimization.

## Portfolio and Data Privacy

This project originated from work on an internal business data-management application.

The portfolio edition is intended to demonstrate the general-purpose software architecture, data-processing methods, and search functionality.

Company-specific configuration, original source spreadsheets, internal diagnostic exports, and business records are excluded from this version.

The demonstration data is generated synthetically and is not representative of any real company's inventory or commercial records.

## Author

**Chu Ba Anh**

BSc Business Analytics - University of Amsterdam

GitHub: [AnhChu1512](https://github.com/AnhChu1512)
Email: chubaanh102@gmail.com

