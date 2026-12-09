# DSA Research Analysis

A reusable, single-page Streamlit dashboard for exploring tabular datasets and demonstrating manually implemented Linear Search, Binary Search, and Quick Sort.

## Included dataset inspected

`SampleSuperstore.xlsx` includes three worksheets:

| Worksheet | Records | Columns |
|---|---:|---:|
| Orders | 9,994 | 21 |
| Returns | 296 | 2 |
| People | 4 | 2 |

The `Orders` worksheet contains order dates, shipping details, customer and product identifiers, segment and geography fields, sales, quantity, discount, and profit. In the supplied source, Orders had no missing values and no exact duplicate rows. Returns and People also had no missing values or exact duplicate rows.

The supplied workbook was an older Excel binary workbook despite its `.xlsx` suffix. It has been converted into a modern `.xlsx` workbook for reliable loading in this project. The row and column contents are retained.

## Features

- Select Orders, Returns, or People from the included workbook.
- Upload CSV, modern Excel (`.xlsx` / `.xlsm`), or JSON data.
- Connect to a SQLite database table by local file path and table name.
- Automatically identify columns, data types, missing values, and distinct counts.
- Search any field. Unique, non-missing fields use exact Binary Search after a manually implemented merge-sort index preparation. Other fields use Linear Search and return all partial, case-insensitive matches.
- Sort by any field using a manually implemented Quick Sort, ascending or descending.
- Display comparison counts, dataset preview, sorted output, and download sorted results as CSV.
- Keep source data intact: duplicate rows and missing cells are not silently removed.

## Project structure

```text
DSA-Research-Analysis/
├── app.py
├── requirements.txt
├── README.md
└── SampleSuperstore.xlsx
```

## Run locally

Python 3.10 or newer is recommended.

### Windows

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Streamlit will print a local URL, normally `http://localhost:8501`.

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository and upload `app.py`, `requirements.txt`, `README.md`, and `SampleSuperstore.xlsx` to its root.
2. Sign in to Streamlit Community Cloud with GitHub.
3. Choose **Create app**, select the repository and branch, and set the main file path to `app.py`.
4. Deploy. Streamlit installs the packages from `requirements.txt`.
5. Keep the bundled workbook in the repository root because the app loads `SampleSuperstore.xlsx` by its relative path.

For larger or private datasets, do not commit confidential data into a public repository. Use the upload option or configure an appropriately secured database connection.

## Algorithm notes

### Linear Search

Scans each row and checks whether the query appears in the selected value (case-insensitive). Worst-case time: `O(n)`; auxiliary space excluding returned matches: `O(1)`.

### Binary Search

Binary Search requires ordered data and this app deliberately restricts it to columns with no missing values and unique keys. The app manually merge-sorts source row positions to prepare an index, then performs exact Binary Search. Index preparation costs `O(n log n)` time and `O(n)` space; the binary lookup itself costs `O(log n)` time. Both preparation comparisons and search comparisons are displayed, so the one-time index setup is visible.

### Quick Sort

Quick Sort manually partitions records by the chosen column. Best/average time is `O(n log n)` and worst-case time is `O(n²)`. The app uses an explicit stack to avoid recursion-depth errors. Mixed types are normalized into a safe comparison key; missing values are placed consistently at the end in ascending order (and at the beginning in descending order).

## Scope and limitations

- Legacy `.xls` files should be saved as `.xlsx` or CSV before upload.
- SQLite support expects a local SQLite database file accessible to the Python process.
- For privacy and safe deployment, the app does not accept arbitrary remote database credentials or connect to arbitrary database servers.
- Binary Search is exact-match only; Linear Search supports partial text matching.
- Quick Sort's comparison count counts comparisons between row keys and pivot keys, not Python runtime overhead.
