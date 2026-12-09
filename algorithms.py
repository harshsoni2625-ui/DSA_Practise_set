"""Manual DSA algorithms used by the Streamlit dashboard."""
from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any

import pandas as pd


def display_value(value: Any) -> str:
    if pd.isna(value):
        return "(Missing)"
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def comparable_key(value: Any) -> tuple[int, int, Any]:
    """Create a stable ordering across numeric, date, string and missing values."""
    if pd.isna(value):
        return (1, 9, "")
    if isinstance(value, (bool, int, float)):
        number = float(value)
        if math.isfinite(number):
            return (0, 0, number)
        return (0, 0, str(number))
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return (0, 1, pd.Timestamp(value).value)
    return (0, 2, str(value).casefold())


def merge_sort_indices(indices: list[int], values: list[Any], comparisons: list[int]) -> list[int]:
    """Manual stable merge sort used to prepare an ordered binary-search index."""
    if len(indices) <= 1:
        return indices[:]
    middle = len(indices) // 2
    left = merge_sort_indices(indices[:middle], values, comparisons)
    right = merge_sort_indices(indices[middle:], values, comparisons)
    merged: list[int] = []
    left_pos = right_pos = 0
    while left_pos < len(left) and right_pos < len(right):
        comparisons[0] += 1
        if comparable_key(values[left[left_pos]]) <= comparable_key(values[right[right_pos]]):
            merged.append(left[left_pos])
            left_pos += 1
        else:
            merged.append(right[right_pos])
            right_pos += 1
    merged.extend(left[left_pos:])
    merged.extend(right[right_pos:])
    return merged


def linear_search(frame: pd.DataFrame, column: str, query: str) -> tuple[list[int], int]:
    """Case-insensitive partial text search; returns all matching row positions."""
    matches: list[int] = []
    comparisons = 0
    needle = query.strip().casefold()
    for position, value in enumerate(frame[column].tolist()):
        comparisons += 1
        if pd.isna(value):
            continue
        if needle in display_value(value).casefold():
            matches.append(position)
    return matches, comparisons


def _parse_query_like(query: str, sample: Any) -> Any:
    """Parse a query as the selected field's scalar type for exact matching."""
    if pd.isna(sample):
        return query
    if isinstance(sample, (int, float)) and not isinstance(sample, bool):
        try:
            number = float(query.strip())
            return int(number) if isinstance(sample, int) and number.is_integer() else number
        except ValueError:
            return query
    if isinstance(sample, (pd.Timestamp, datetime, date)):
        try:
            return pd.to_datetime(query.strip())
        except Exception:
            return query
    if isinstance(sample, bool):
        return query.strip().casefold() in ("true", "1", "yes")
    return query.strip()


def binary_search_unique(frame: pd.DataFrame, column: str, query: str) -> tuple[list[int], int, int]:
    """Exact Binary Search on a unique, non-null field.

    Returns source row positions, lookup comparisons, and index-build comparisons.
    """
    values = frame[column].tolist()
    build_comparisons = [0]
    ordered_positions = merge_sort_indices(list(range(len(values))), values, build_comparisons)
    if not ordered_positions:
        return [], 0, build_comparisons[0]
    target = _parse_query_like(query, values[ordered_positions[0]])
    target_key = comparable_key(target)
    low, high = 0, len(ordered_positions) - 1
    comparisons = 0
    while low <= high:
        middle = (low + high) // 2
        source_position = ordered_positions[middle]
        current_key = comparable_key(values[source_position])
        comparisons += 1
        if current_key == target_key:
            return [source_position], comparisons, build_comparisons[0]
        if current_key < target_key:
            low = middle + 1
        else:
            high = middle - 1
    return [], comparisons, build_comparisons[0]


def quick_sort_records(records: list[dict[str, Any]], column: str, descending: bool = False) -> tuple[list[dict[str, Any]], int]:
    """Manual Quick Sort with an explicit stack and mixed-type-safe comparison."""
    items = records[:]
    comparison_count = [0]

    def compare(left: dict[str, Any], right: dict[str, Any]) -> int:
        comparison_count[0] += 1
        left_key = comparable_key(left.get(column))
        right_key = comparable_key(right.get(column))
        result = (left_key > right_key) - (left_key < right_key)
        return -result if descending else result

    def partition(low: int, high: int) -> int:
        pivot = items[high]
        boundary = low - 1
        for current in range(low, high):
            if compare(items[current], pivot) <= 0:
                boundary += 1
                items[boundary], items[current] = items[current], items[boundary]
        items[boundary + 1], items[high] = items[high], items[boundary + 1]
        return boundary + 1

    if len(items) > 1:
        stack = [(0, len(items) - 1)]
        while stack:
            low, high = stack.pop()
            while low < high:
                pivot_index = partition(low, high)
                left_size = pivot_index - low
                right_size = high - pivot_index
                if left_size < right_size:
                    if pivot_index + 1 < high:
                        stack.append((pivot_index + 1, high))
                    high = pivot_index - 1
                else:
                    if low < pivot_index - 1:
                        stack.append((low, pivot_index - 1))
                    low = pivot_index + 1
    return items, comparison_count[0]
