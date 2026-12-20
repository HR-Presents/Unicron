import math


def fmt(value):
    if isinstance(value, (int, float)):
        if math.isfinite(value):
            return f"{value:,.2f}".rstrip("0").rstrip(".")
    return "Unavailable"


def build_report(result):
    quality = result.get("quality", {})
    numeric = result.get("numeric_analysis", {})
    trends = result.get("trends", {})

    lines = [
        "## Dataset overview",
        "",
        f'- Records: {result["rows"]:,}',
        f'- Columns: {result["columns"]:,}',
        f'- Numerical columns analyzed: {len(numeric)}',
        "- Units and currency: not specified.",
        f'- Analysis scope: {result.get("scope", "single table")}',
        "",
        "## Data quality",
        "",
        f'- Total cells: {quality.get("total_cells", 0):,}',
        f'- Missing cells: {quality.get("missing_cells", 0):,}',
        f'- Duplicate rows: {quality.get("duplicate_rows", 0):,}',
        f'- Completeness: {fmt(quality.get("completeness_percent"))}%',
        "",
        "Completeness does not establish data accuracy.",
        "",
        "## Statistical findings",
        "",
    ]

    for name, stats in list(numeric.items())[:8]:
        trend = trends.get(name, {})

        lines.extend([
            f"### {name}",
            "",
            f'- Total: {fmt(stats.get("sum"))}',
            f'- Mean: {fmt(stats.get("mean"))}',
            f'- Median: {fmt(stats.get("median"))}',
            f'- Minimum: {fmt(stats.get("minimum"))}',
            f'- Maximum: {fmt(stats.get("maximum"))}',
            f'- Potential outliers: {stats.get("potential_outliers", 0)}',
        ])

        change = trend.get("percentage_change")

        if change is not None:
            lines.append(
                f"- First-to-last change: {fmt(change)}%"
            )

        lines.append("")

    correlations = result.get("correlations", [])

    if correlations:
        lines.extend(["## Numerical relationships", ""])

        for item in correlations[:5]:
            lines.append(
                f'- {item["first"]} / {item["second"]}: '
                f'{item["correlation"]:.4f}'
            )

        lines.extend([
            "",
            "Correlation does not establish causation.",
            "",
        ])

    lines.extend([
        "## Limitations",
        "",
        "- Changes follow original row order, not verified chronology.",
        "- Potential outliers are not confirmed errors.",
        "- Statistics describe the supplied dataset only.",
    ])

    if result["rows"] < 30:
        lines.append(
            "- Small sample size limits generalization."
        )

    if len(numeric) > 8:
        lines.append(
            "- This report summarizes the first eight numerical columns."
        )

    return "\n".join(lines)
