import csv
from pathlib import Path
from typing import Iterable, Mapping, Any


def write_csv(rows: Iterable[Mapping[str, Any]], output: str | Path) -> int:
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    fieldnames: list[str] = []
    buffered_rows: list[dict[str, Any]] = []

    for row in rows:
        normalized = {key: _format_value(value) for key, value in row.items()}
        for key in normalized:
            if key not in fieldnames:
                fieldnames.append(key)
        buffered_rows.append(normalized)

    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in buffered_rows:
            writer.writerow(row)
            count += 1
    return count


def _format_value(value: Any) -> Any:
    if isinstance(value, list):
        return " ".join(str(item) for item in value if item)
    if value is None:
        return ""
    return value
