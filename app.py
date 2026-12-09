"""Reusable DSA Research Analysis dashboard.

Manual algorithms:
- Linear search scans all candidate rows.
- Binary search is used only when the selected field is non-null and unique;
  a temporary sorted index is built with a manual merge sort so the search
  precondition is explicit and the source dataframe is not mutated.
- Quick sort sorts records using a safe, normalized comparison key.
"""
from __future__ import annotations

import math
import sqlite3
from typing import Any

import pandas as pd
import streamlit as st

st.set_page_config(page_title="DSA Research Analysis", page_icon="📊", layout="wide")

# ----------------------------- Data loading -----------------------------
def read_uploaded_file(uploaded_file) -> pd.DataFrame:
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        return pd.read_csv(uploaded_file)
    if name.endswith((".xlsx", ".xlsm")):
        return pd.read_excel(uploaded_file)
    if name.endswith(".xls"):
        raise ValueError("This is a legacy .xls file. Save it as .xlsx or CSV, then upload again.")
    if name.endswith(".json"):
        return pd.read_json(uploaded_file)
    raise ValueError("Unsupported file. Upload CSV, XLSX, XLSM, or JSON.")


def load_sqlite(connection_string: str, table_name: str) -> pd.DataFrame:
    """Read one table from SQLite; identifiers are validated before SQL use."""
    if not table_name.replace("_", "").isalnum():
        raise ValueError("Table name may contain only letters, numbers, and underscores.")
    with sqlite3.connect(connection_string) as connection:
        return pd.read_sql_query(f'SELECT * FROM "{table_name}"', connection)


def normalize_frame(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame.columns = [str(col).strip() or f"Column_{i+1}" for i, col in enumerate(frame.columns)]
    # Make duplicate column labels safe and distinguishable.
    counts: dict[str, int] = {}
    new_columns = []
    for col in frame.columns:
        counts[col] = counts.get(col, 0) + 1
        new_columns.append(col if counts[col] == 1 else f"{col}_{counts[col]}")
    frame.columns = new_columns
    return frame


def scalar(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            pass
    return value


def display_value(value: Any) -> str:
    if pd.isna(value):
        return "(Missing)"
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


from algorithms import binary_search_unique, linear_search, quick_sort_records


# ----------------------------- UI helpers -----------------------------
def records_frame(records: list[dict[str, Any]], columns: list[str]) -> pd.DataFrame:
    return pd.DataFrame(records, columns=columns)


def make_observations(frame: pd.DataFrame, duplicate_count: int) -> list[str]:
    observations = [f"The selected dataset contains {len(frame):,} records across {len(frame.columns):,} columns."]
    if duplicate_count:
        observations.append(f"There are {duplicate_count:,} exact duplicate rows. They are retained in the analysis; no rows are silently deleted.")
    else:
        observations.append("No exact duplicate rows were detected.")
    missing_total = int(frame.isna().sum().sum())
    if missing_total:
        observations.append(f"The dataset contains {missing_total:,} missing cell values. Missing values are displayed and sorted safely.")
    else:
        observations.append("No missing cell values were detected in this dataset.")
    numeric_columns = frame.select_dtypes(include="number").columns.tolist()
    if numeric_columns:
        observations.append("Numeric columns available for descriptive statistics: " + ", ".join(numeric_columns[:8]) + ("…" if len(numeric_columns) > 8 else "."))
    else:
        observations.append("No numeric columns were detected, so numeric summary statistics are not available.")
    return observations


# ----------------------------- Main page -----------------------------
st.title("DSA Research Analysis")
st.caption("A reusable dataset explorer demonstrating manual Linear Search, Binary Search, and Quick Sort.")

with st.sidebar:
    st.header("Dataset source")
    source = st.radio("Choose data source", ["Included SampleSuperstore workbook", "Upload CSV / Excel / JSON", "SQLite database"])
    sheet_choice = None
    uploaded_file = None
    sqlite_path = ""
    sqlite_table = ""
    if source == "Upload CSV / Excel / JSON":
        uploaded_file = st.file_uploader("Upload dataset", type=["csv", "xlsx", "xlsm", "json"])
    elif source == "SQLite database":
        sqlite_path = st.text_input("SQLite database file path", placeholder="database.db")
        sqlite_table = st.text_input("Table name", placeholder="orders")
    else:
        st.caption("Bundled workbook: Orders, Returns, and People sheets.")
        sheet_choice = st.selectbox("Select worksheet", ["Orders", "Returns", "People"])

try:
    if source == "Included SampleSuperstore workbook":
        frame = pd.read_excel("SampleSuperstore.xlsx", sheet_name=sheet_choice)
        dataset_label = f"SampleSuperstore.xlsx · {sheet_choice}"
    elif source == "Upload CSV / Excel / JSON":
        if uploaded_file is None:
            st.info("Upload a file in the sidebar to begin. The dashboard layout will remain the same for any supported dataset.")
            st.stop()
        frame = read_uploaded_file(uploaded_file)
        dataset_label = uploaded_file.name
    else:
        if not sqlite_path or not sqlite_table:
            st.info("Enter the SQLite database path and table name in the sidebar.")
            st.stop()
        frame = load_sqlite(sqlite_path, sqlite_table)
        dataset_label = f"SQLite · {sqlite_table}"

    frame = normalize_frame(frame)
    if frame.empty or len(frame.columns) == 0:
        st.error("The selected source contains no usable records or columns.")
        st.stop()
except Exception as error:
    st.error(f"Could not load the selected dataset: {error}")
    st.stop()

all_columns = frame.columns.tolist()
row_count, column_count = frame.shape
duplicate_count = int(frame.duplicated().sum())
missing_count = int(frame.isna().sum().sum())

st.subheader("1. Dataset overview")
st.write(f"**Dataset:** {dataset_label}")
metric_cols = st.columns(4)
metric_cols[0].metric("Total records", f"{row_count:,}")
metric_cols[1].metric("Total columns", f"{column_count:,}")
metric_cols[2].metric("Missing cells", f"{missing_count:,}")
metric_cols[3].metric("Exact duplicate rows", f"{duplicate_count:,}")

with st.expander("Column structure and data types"):
    schema = pd.DataFrame({"Column": all_columns, "Data type": [str(frame[c].dtype) for c in all_columns], "Missing values": [int(frame[c].isna().sum()) for c in all_columns], "Unique non-missing values": [int(frame[c].nunique(dropna=True)) for c in all_columns]})
    st.dataframe(schema, use_container_width=True, hide_index=True)

st.subheader("2. Dataset preview")
preview_rows = st.slider("Preview rows", min_value=5, max_value=min(100, max(5, row_count)), value=min(10, max(5, row_count)))
st.dataframe(frame.head(preview_rows), use_container_width=True, hide_index=True)

st.divider()
st.subheader("3. Search records")
st.caption("Choose any column. Unique, non-missing columns use exact Binary Search; all other columns use Linear Search with case-insensitive partial matching.")
search_col1, search_col2 = st.columns([1, 2])
search_column = search_col1.selectbox("Search column", all_columns, key="search_column")
search_query = search_col2.text_input("Search value", placeholder="Enter an exact key or text to find", key="search_query")

if st.button("Run search", type="primary", use_container_width=False):
    if not search_query.strip():
        st.warning("Enter a search value first.")
    else:
        unique_binary = frame[search_column].notna().all() and frame[search_column].is_unique
        if unique_binary:
            positions, comparisons, build_comparisons = binary_search_unique(frame, search_column, search_query)
            algorithm_name = "Binary Search"
            st.session_state["search_output"] = {"positions": positions, "comparisons": comparisons, "build_comparisons": build_comparisons, "algorithm": algorithm_name, "column": search_column, "query": search_query}
        else:
            positions, comparisons = linear_search(frame, search_column, search_query)
            st.session_state["search_output"] = {"positions": positions, "comparisons": comparisons, "build_comparisons": 0, "algorithm": "Linear Search", "column": search_column, "query": search_query}

if "search_output" in st.session_state:
    output = st.session_state["search_output"]
    st.markdown(f"**Algorithm used:** {output['algorithm']} · **Field:** `{output['column']}` · **Query:** `{output['query']}`")
    s1, s2, s3 = st.columns(3)
    s1.metric("Matching records", f"{len(output['positions']):,}")
    s2.metric("Search comparisons", f"{output['comparisons']:,}")
    s3.metric("Index preparation comparisons", f"{output['build_comparisons']:,}" if output['algorithm'] == "Binary Search" else "Not applicable")
    if output["positions"]:
        st.dataframe(frame.iloc[output["positions"]], use_container_width=True, hide_index=True)
    else:
        st.info("No matching records were found. Check the spelling or try another search field/value.")

st.divider()
st.subheader("4. Sort dataset using Quick Sort")
sort_col1, sort_col2 = st.columns(2)
sort_column = sort_col1.selectbox("Sort by column", all_columns, key="sort_column")
sort_order = sort_col2.selectbox("Sort order", ["Ascending", "Descending"])
if st.button("Run Quick Sort", type="primary"):
    records = frame.to_dict(orient="records")
    sorted_records, sort_comparisons = quick_sort_records(records, sort_column, sort_order == "Descending")
    st.session_state["sort_output"] = {"records": sorted_records, "comparisons": sort_comparisons, "column": sort_column, "order": sort_order}

if "sort_output" in st.session_state:
    output = st.session_state["sort_output"]
    st.markdown(f"**Algorithm:** Quick Sort · **Column:** `{output['column']}` · **Order:** {output['order']}")
    st.metric("Quick Sort comparisons", f"{output['comparisons']:,}")
    st.dataframe(records_frame(output["records"], all_columns), use_container_width=True, hide_index=True, height=420)
    csv_bytes = records_frame(output["records"], all_columns).to_csv(index=False).encode("utf-8")
    st.download_button("Download sorted results as CSV", csv_bytes, file_name="quick_sort_results.csv", mime="text/csv")

st.divider()
st.subheader("5. Algorithm explanations and complexity")
with st.expander("Linear Search"):
    st.write("Checks each record one by one and compares the selected field with the search text. The implementation supports case-insensitive partial matches and returns every matching record.")
    st.code("Best: O(1) · Average: O(n) · Worst: O(n)\nAuxiliary space: O(1), excluding returned matches", language="text")
with st.expander("Binary Search"):
    st.write("Used only when every value in the selected column is present and unique. A manually merge-sorted list of source positions is prepared first, then binary search performs exact matching. This avoids falsely applying Binary Search to unsorted or duplicate-key fields.")
    st.code("Index preparation: O(n log n) time, O(n) auxiliary space\nBinary search after preparation: O(log n) time, O(1) auxiliary space\nCombined run includes index preparation + search", language="text")
with st.expander("Quick Sort"):
    st.write("Partitions records around a pivot and recursively divides the ordering problem. This implementation uses an explicit stack, handles mixed values and missing values with a consistent comparison key, and does not call Python's built-in sorting functions.")
    st.code("Best/Average: O(n log n) · Worst: O(n²)\nAuxiliary space: O(log n) average stack; O(n) worst case", language="text")

st.divider()
st.subheader("6. Research observations and conclusion")
for observation in make_observations(frame, duplicate_count):
    st.write(f"- {observation}")
st.write("**Conclusion:** The dashboard adapts its columns, schema summary, search strategy, and sorting controls to the selected dataset. Binary Search is restricted to fields that satisfy its unique-key and non-missing preconditions; Linear Search remains available for all other fields. Quick Sort is applied to the selected column without using built-in sorting as a substitute.")
st.caption("Note: comparison counts show the executed algorithm's key comparisons. Binary Search also reports the comparisons required to prepare its sorted index, so its setup cost is not hidden.")
