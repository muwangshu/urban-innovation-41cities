"""Optional direct comparison with Table 3 in the manuscript."""

from pathlib import Path
import argparse
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import pandas as pd
from src.inputs import ROOT

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def data_rows(doc, first_header):
    with ZipFile(doc) as z:
        part = ET.fromstring(z.read("word/document.xml"))
    for table in part.iter(W + "tbl"):
        grid = [
            ["".join(t.text or "" for t in c.iter(W + "t")).strip() for c in row.findall(W + "tc")]
            for row in table.findall(W + "tr")
        ]
        if grid and grid[0][0] == first_header:
            return grid[1:]
    raise ValueError(f"No table starting with {first_header}")


def compare(rows, ref, name):
    if len(rows) != len(ref):
        raise AssertionError(f"{name}: different row counts")
    count = 0
    for i, (x, y) in enumerate(zip(rows, ref), 1):
        if len(x) != len(y):
            raise AssertionError(f"{name}: different column counts on row {i}")
        for j, (a, b) in enumerate(zip(x, y), 1):
            if a != b:
                raise AssertionError(f"{name}, row {i}, column {j}: computed {a!r}, Word {b!r}")
            count += 1
    print(f"{name}: {count} body cells match")
    return count


def check(tables, manuscript):
    def read(stem):
        return pd.read_csv(tables / (stem + ".csv")).itertuples(index=False)

    def f(x):
        return f"{x:,.1f}"

    def g(x):
        return f"{x:,}"

    main = [
        [
            r.group,
            g(r.blocks),
            g(r.cities),
            f(r.multi_pct),
            f(r.residential_pct),
            f(r.industrial_pct),
            f(r.commercial_pct),
            f(r.higher_ed_pct),
        ]
        for r in read("table3")
    ]
    return compare(main, data_rows(manuscript, "Sample / hotspot type"), "Table 3")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manuscript", type=Path, required=True)
    parser.add_argument("--tables", type=Path, default=ROOT / "source_data")
    args = parser.parse_args()
    print("PASS", check(args.tables, args.manuscript))
