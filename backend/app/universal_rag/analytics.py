from pathlib import Path
import math
import pandas as pd
import numpy as np
import json
from .profiling import profile_dataset


def safe_number(value):
    if pd.isna(value):
        return None

    if isinstance(value, (int, np.integer)):
        n = int(value)
        return n if abs(n) <= 2**53 - 1 else None
    value = float(value)
    return value if math.isfinite(value) and abs(value) <= 2**53 - 1 else None


def analyze_dataset(filename):
    path = Path(filename)

    if not path.is_file():
        raise FileNotFoundError(path)

    if path.stat().st_size > 50 * 1024 * 1024:
        raise ValueError("Dataset exceeds size limit")

    suffix = path.suffix.lower()

    max_rows, max_columns, max_cells = 100_000, 200, 2_000_000
    scope = "single table"
    if suffix == ".csv":
        frame = pd.read_csv(path, nrows=max_rows + 1)
    elif suffix == ".xlsx":
        frame = pd.read_excel(path, sheet_name=0, nrows=max_rows + 1)
        scope = "first worksheet only"
    elif suffix == ".json":
        frame = pd.read_json(path)
    else:
        raise ValueError("Unsupported dataset format")
    if len(frame) > max_rows or len(frame.columns) > max_columns or frame.size > max_cells:
        raise ValueError("Dataset exceeds interactive analytics resource limit")
    if not frame.columns.is_unique:
        raise ValueError("Duplicate column labels are unsupported")
    quality_warnings = []
    for column in frame.columns:
        series = frame[column]
        if pd.api.types.is_numeric_dtype(series):
            invalid = series.isin([np.inf, -np.inf])
            if invalid.any():
                quality_warnings.append(f"{column}: {int(invalid.sum())} non-finite observations treated as missing.")
                frame[column] = series.replace([np.inf, -np.inf], np.nan)
        elif series.map(lambda x: isinstance(x, (dict, list))).any():
            frame[column] = series.map(lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False) if isinstance(x, (dict, list)) else x)
            quality_warnings.append(f"{column}: nested JSON values represented as categorical JSON strings.")
    if scope != "single table":
        quality_warnings.append("Excel analytics covers the first worksheet only.")

    result = {
        "document": path.name,
        "scope": scope,
        "rows": int(len(frame)),
        "columns": int(len(frame.columns)),
        "column_names": [
            str(c) for c in frame.columns
        ],
        "missing_values": {
            str(c): int(v)
            for c, v in frame.isna().sum().items()
        },
        "duplicate_rows": int(
            frame.duplicated().sum()
        ),
        "numeric_analysis": {},
        "correlations": [],
    }

    numeric = frame.select_dtypes(include="number")

    for column in numeric.columns:
        series = numeric[column].dropna()

        if series.empty:
            continue

        if pd.api.types.is_integer_dtype(series):
            exact_sum = sum(int(x) for x in series)
        else:
            try:
                exact_sum = math.fsum(float(x) for x in series)
            except (ValueError, OverflowError):
                exact_sum = None
        # Values beyond JS's safe integer range cannot be displayed faithfully.
        if any(abs(float(x)) > 2**53 - 1 for x in (series.min(), series.max())):
            quality_warnings.append(f"{column}: numerical range exceeds safe display precision; statistics withheld.")
            continue
        if exact_sum is None or abs(exact_sum) > 2**53 - 1:
            quality_warnings.append(f"{column}: total exceeds safe display precision; total withheld.")
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1

        outliers = (
            (series < q1 - 1.5 * iqr)
            | (series > q3 + 1.5 * iqr)
        )

        result["numeric_analysis"][str(column)] = {
            "count": int(series.count()),
            "sum": safe_number(exact_sum),
            "mean": safe_number(series.mean()),
            "median": safe_number(series.median()),
            "minimum": safe_number(series.min()),
            "maximum": safe_number(series.max()),
            "standard_deviation": safe_number(series.std()),
            "potential_outliers": int(outliers.sum()),
        }

    correlation = numeric.corr()

    for i, first in enumerate(correlation.columns):
        for second in correlation.columns[i+1:]:
            value = safe_number(
                correlation.loc[first, second]
            )

            if value is not None:
                result["correlations"].append({
                    "first": str(first),
                    "second": str(second),
                    "correlation": round(value, 4),
                })

    result["correlations"].sort(
        key=lambda x: abs(x["correlation"]),
        reverse=True,
    )

    result.update(profile_dataset(frame))
    result["warnings"].extend(quality_warnings)

    return result
