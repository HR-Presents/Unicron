import math
import numpy as np
import pandas as pd


def number(value):
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError, OverflowError):
        return None


def profile_dataset(frame):
    rows, columns = frame.shape

    missing = int(frame.isna().sum().sum())
    duplicates = int(frame.duplicated().sum())
    total_cells = rows * columns

    result = {
        "quality": {
            "total_cells": total_cells,
            "missing_cells": missing,
            "completeness_percent": round(
                100 * (1 - missing / total_cells), 2
            ) if total_cells else None,
            "duplicate_rows": duplicates,
            "unique_rows": rows - duplicates,
        },
        "column_profiles": {},
        "distributions": {},
        "categorical_analysis": {},
        "trends": {},
        "chart_data": {},
        "warnings": [],
    }

    if missing:
        result["warnings"].append(
            f"{missing} missing values detected."
        )

    if duplicates:
        result["warnings"].append(
            f"{duplicates} duplicate rows detected."
        )

    for column in frame.columns:
        name = str(column)
        series = frame[column]

        result["column_profiles"][name] = {
            "dtype": str(series.dtype),
            "missing": int(series.isna().sum()),
            "unique": int(series.nunique(dropna=True)),
        }

        if pd.api.types.is_numeric_dtype(series):

            clean = pd.to_numeric(
                series, errors="coerce"
            ).replace(
                [np.inf, -np.inf], np.nan
            )

            valid = clean.dropna()

            if valid.empty:
                continue

            if max(abs(float(valid.min())), abs(float(valid.max()))) > 2**53 - 1:
                continue
            values = valid.to_numpy(dtype=float)

            counts, edges = np.histogram(
                values,
                bins=min(12, max(1, int(np.sqrt(len(values)))))
            )

            result["distributions"][name] = [
                {
                    "lower": number(edges[i]),
                    "upper": number(edges[i + 1]),
                    "count": int(count),
                }
                for i, count in enumerate(counts)
            ]

            positions = np.linspace(
                0,
                len(clean) - 1,
                min(len(clean), 200),
                dtype=int,
            )

            result["chart_data"][name] = [
                {
                    "row": int(i) + 1,
                    "value": number(clean.iloc[i]),
                }
                for i in positions
            ]

            first = number(valid.iloc[0])
            last = number(valid.iloc[-1])

            change = (
                number(last - first)
                if first is not None and last is not None
                else None
            )

            percentage = (
                number(change / abs(first) * 100)
                if first and change is not None
                else None
            )

            result["trends"][name] = {
                "first": first,
                "last": last,
                "absolute_change": change,
                "percentage_change": percentage,
                "basis": "original_row_order",
                "observations": int(len(valid)),
            }

        else:
            counts = series.dropna().astype(str).value_counts()

            result["categorical_analysis"][name] = [
                {
                    "category": str(label)[:200],
                    "count": int(count),
                }
                for label, count in counts.head(15).items()
            ]

    return result
