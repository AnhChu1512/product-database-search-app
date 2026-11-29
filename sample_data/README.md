# Synthetic sample data for Product Database App

All rows are synthetic and intentionally generated for demonstration. No original employer source data is used.

## Files and scenarios

| File | Approximate data rows | Purpose |
|---|---:|---|
| `01_general_catalog.xlsx` | 1,200 | Normal import, unknown extra columns, blank rows, mixed prices/currencies, resolved and unresolved rows |
| `02_alias_variations_multisheet.xlsx` | 1,040 over 4 sheets | Every one of the four aliases for each field (one per sheet); varied header positions (rows 1, 3, 5, 8) |
| `03_large_mixed_formats.xlsx` | 1,550 | Large import, reordered fields, metadata preamble (header at row 11), numeric-looking codes, missing values |
| `04_unresolved_and_noise.xlsx` | 660 | Workbook with irrelevant instructions sheet, usable data sheet without product code column, unresolved search |
| `05_edge_cases.xlsx` | 420 | Duplicate alias columns, repeated header row inside data, blank rows, negative prices |

**Total generated product-like rows:** 4,870 (plus deliberate extra rows and metadata).

## Expected and exploratory behavior

- Rows with non-empty product codes are classified as resolved (unless otherwise invalid).
- Rows without product codes but with a name/description/part number are classified as unresolved.
- Rows with no identifying fields are excluded.
- The `price` parser accepts numeric, common US/EU decimal formats, and currency-prefixed text. Negative prices are invalid. The string `not quoted` is treated as a missing price rather than throwing an error.
- An extra header such as `Warehouse Zone` should appear as an unknown column (without breaking an otherwise usable sheet).
- `04_unresolved_and_noise.xlsx` omits the product code column on purpose.
- `05_edge_cases.xlsx` contains a **deliberate repeated header line inside data**, which is an exploratory test, not an assertion that the importer automatically excludes repeated header rows. It also has two aliases mapping to `name`; importer keeps the first recognized alias and reports the duplicate.
- Four alias options for every mapped field are exercised in workbook 02, once per sheet.
- Some product codes intentionally recur across files to test product deduplication/multiple sources.

## Data coverage limitations

These workbooks test representative import and alias behaviors, not every possible input combination or a complete regression suite. In particular, legacy binary `.xls` conversion, encrypted/corrupted workbooks, hidden-sheet filtering, and update/delete synchronization need separate tests. A full correctness claim also requires running the importer and checking record counts against expectations.
