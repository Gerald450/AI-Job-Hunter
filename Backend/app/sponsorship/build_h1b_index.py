"""Aggregate the DOL LCA disclosure workbook into a company lookup.

Download the cumulative FY file (Q4) from
https://www.dol.gov/agencies/eta/foreign-labor/performance
and pass its path:

    python -m sponsorship.build_h1b_index /path/to/LCA_Disclosure_Data_FY2026_Q4.xlsx

Writes Backend/app/data/h1b_employers.json. The workbook itself is not kept.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

from sponsorship.h1b import SOFTWARE_SOC_CODES, normalize_employer

_OUTPUT = Path(__file__).resolve().parents[1] / "data" / "h1b_employers.json"
_SOURCE_URL = "https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q4.xlsx"
_PERIOD = "FY2026 (determinations from 2025-10-01 through 2026-09-30)"


def _header_map(header: tuple) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for index, cell in enumerate(header):
        if cell is None:
            continue
        mapping[str(cell).strip().upper()] = index
    return mapping


def _cell(row: tuple, index: int):
    if index < 0 or index >= len(row):
        return None
    return row[index]


def _as_date(value) -> str:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if value is None:
        return ""
    text = str(value).strip()
    return text[:10]


def _soc_key(value) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if len(text) >= 7 and text[2] == "-":
        return text[:7]
    return text


def build(workbook_path: Path, output_path: Path) -> dict:
    software = set(SOFTWARE_SOC_CODES)
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        sheet = workbook[workbook.sheetnames[0]]
        rows = sheet.iter_rows(values_only=True)
        header = next(rows)
        columns = _header_map(header)
        required = ("EMPLOYER_NAME", "CASE_STATUS", "VISA_CLASS", "SOC_CODE")
        missing = [name for name in required if name not in columns]
        if missing:
            raise SystemExit(f"Workbook is missing columns: {', '.join(missing)}")

        name_i = columns["EMPLOYER_NAME"]
        status_i = columns["CASE_STATUS"]
        visa_i = columns["VISA_CLASS"]
        soc_i = columns["SOC_CODE"]
        decision_i = columns.get("DECISION_DATE", -1)

        totals: dict[str, dict] = {}
        seen = 0
        kept = 0
        for row in rows:
            seen += 1
            if _cell(row, visa_i) != "H-1B":
                continue
            if _cell(row, status_i) != "Certified":
                continue
            if _soc_key(_cell(row, soc_i)) not in software:
                continue
            raw_name = _cell(row, name_i)
            key = normalize_employer(raw_name if isinstance(raw_name, str) else None)
            if not key:
                continue
            kept += 1
            decision = _as_date(_cell(row, decision_i)) if decision_i >= 0 else ""
            bucket = totals.get(key)
            if bucket is None:
                bucket = {
                    "filings": 0,
                    "latest": "",
                    "names": Counter(),
                }
                totals[key] = bucket
            bucket["filings"] += 1
            if isinstance(raw_name, str) and raw_name.strip():
                bucket["names"][raw_name.strip()] += 1
            if decision and decision > bucket["latest"]:
                bucket["latest"] = decision
    finally:
        workbook.close()

    employers = {
        key: {
            "filings": bucket["filings"],
            "latest": bucket["latest"],
            "name": bucket["names"].most_common(1)[0][0] if bucket["names"] else key,
        }
        for key, bucket in totals.items()
    }

    payload = {
        "source_file": workbook_path.name,
        "source_url": _SOURCE_URL,
        "period": _PERIOD,
        "visa_class": "H-1B",
        "case_status": "Certified",
        "soc_codes": list(SOFTWARE_SOC_CODES),
        "rows_scanned": seen,
        "filings_kept": kept,
        "employer_count": len(employers),
        "employers": employers,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return payload


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--output", type=Path, default=_OUTPUT)
    args = parser.parse_args(argv)
    payload = build(args.workbook, args.output)
    print(
        f"Wrote {args.output} employers={payload['employer_count']} "
        f"filings={payload['filings_kept']} rows={payload['rows_scanned']}"
    )


if __name__ == "__main__":
    main(sys.argv[1:])
