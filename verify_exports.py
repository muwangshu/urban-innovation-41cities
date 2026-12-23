"""Optional audit of the public CSV exports against the original workbook containers.

Install openpyxl 3.1.5 and pass the directory of workbooks. No workbook is
needed for the analysis. This audit reads saved values, including blank cells.
"""
import argparse
import csv
from hashlib import file_digest
from itertools import zip_longest
from pathlib import Path

SHEETS = [
    ("微观区位计算结果", "Sheet1", "blocks", 32721, 103),
    ("微观区位计算结果", "字段名称", "block_fields", 104, 3),
    ("城市类型_更新", "Sheet1", "city_types", 696, 4),
    ("案例街区", "Sheet1", "case_sources", 17, 4),
    ("案例街区", "Sheet2", "case_ids", 8, 8),
]
PUBLIC = Path(__file__).resolve().parent / "data" / "raw"


def audit(folder):
    from openpyxl import load_workbook
    for book, sheet, name, nr, nc in SHEETS:
        path = folder / (book + ".xlsx")
        target = PUBLIC / (name + ".csv")
        wb = load_workbook(path, read_only=True, data_only=True)
        try:
            ws = wb[sheet]
            if (ws.max_row, ws.max_column) != (nr, nc):
                raise ValueError(f"{name}: worksheet dimensions {ws.max_row} x {ws.max_column}")
            rows = ws.iter_rows(values_only=True)
            with target.open(encoding="utf-8-sig", newline="") as f:
                for i, (row, out) in enumerate(zip_longest(rows, csv.reader(f)), 1):
                    if row is None or out is None or len(row) != len(out):
                        raise ValueError(f"{name}: row shape at {i}")
                    for j, (value, text) in enumerate(zip(row, out), 1):
                        if ("" if value is None else str(value)) != text:
                            raise ValueError(f"{name}: row {i}, column {j}, {value!r} vs {text!r}")
            if i != nr:
                raise ValueError(f"{name}: unexpected number of rows")
            with target.open("rb") as f:
                print("PASS", name, nr, nc, file_digest(f, "sha256").hexdigest())
        finally:
            wb.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbooks", type=Path)
    audit(parser.parse_args().workbooks)
