"""Reproduce the manuscript, redraw aggregate results or run a synthetic demonstration."""

import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
import time

os.environ.setdefault("MPLBACKEND", "Agg")
from src import __version__
from src.inputs import ROOT, DATA, RAW_FILE, digest, read_blocks
from src.tables import CASE_FILE, summarize
from src.analysis import fit_models
from src.validate import replay, checks


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["demo", "replay", "full", "custom"])
    p.add_argument("--input", type=Path, help="Path to a compatible block CSV (custom only)")
    p.add_argument("--out", type=Path, help="New output directory (default: unique runs subfolder)")
    p.add_argument(
        "--maps", type=Path, default=DATA / "maps", help="Directory from prepare_maps.py"
    )
    p.add_argument("--no-figures", action="store_true", help="Run tables and checks only")
    p.add_argument("--dpi", type=int, default=420, choices=range(100, 601), metavar="100..600")
    a = p.parse_args()
    a.cases = None
    if a.mode != "custom" and a.input:
        p.error("--input applies to custom only")
    if a.mode == "custom" and not a.input:
        p.error("custom requires --input")
    if a.mode == "full":
        a.input = ROOT / RAW_FILE
        a.cases = ROOT / CASE_FILE
    if a.mode == "demo":
        a.input = DATA / "synthetic.csv"
    for f in [a.input, a.cases]:
        if f and not f.is_file():
            p.error(f"Missing input: {f.name}")
    return a


def main():
    t0 = time.perf_counter()
    a = arguments()
    dest = (a.out or ROOT / "runs" / (a.mode + "_" + time.strftime("%Y%m%d_%H%M%S"))).resolve()
    if any(
        r in (dest, *dest.parents)
        for r in [
            ROOT / "source_data",
            ROOT / "data",
            ROOT / "src",
            ROOT / "tests",
            ROOT / "reference",
        ]
    ):
        raise ValueError("Choose an output outside the bundled inputs and code.")
    dest.mkdir(parents=True, exist_ok=False)
    print(f"Mode {a.mode} | output {dest}", flush=True)
    tables = dest / "tables"
    tables.mkdir()
    if a.mode == "replay":
        print("Aggregate replay. Posterior inputs are supplied summaries.", flush=True)
        replay(tables)
    else:
        blocks = read_blocks(a.input, verify_source=a.mode == "full")
        if a.mode == "full":
            from src.preparation import prepare, compare_processed
            prepared = dest / "processed"
            prepare(blocks, a.cases, prepared)
            compare_processed(prepared, DATA / "processed")
        summarize(blocks, tables, study=a.mode == "full", annotations=a.cases)
        fit_models(blocks, tables, quick=a.mode == "demo")
    report = checks(tables, a.mode)
    if not a.no_figures:
        from src.figures import draw

        draw(tables, dest / "figures", a.mode, a.maps, a.dpi)
    results = sorted(f for f in dest.rglob("*") if f.is_file())
    packages = [
        line.split("==")[0]
        for line in (ROOT / "requirements.txt").read_text().splitlines()
        if "==" in line
    ]
    inputs = {"blocks": digest(a.input)} if a.input else {}
    if a.mode != "custom":
        base = ROOT / ("reference/demo" if a.mode == "demo" else "source_data")
        inputs["reference_tables"] = {p.name: digest(p) for p in sorted(base.glob("*.csv"))}
    if a.cases:
        inputs["case_ids"] = digest(a.cases)
    if a.mode == "full":
        inputs["cities"] = digest(DATA / "cities.csv")
        inputs["city_types"] = digest(DATA / "raw/city_types.csv")
    if a.mode in ("full", "replay"):
        if not a.no_figures:
            inputs["maps"] = {p.name: digest(p) for p in sorted(a.maps.iterdir()) if p.is_file()}
    report.update(
        version=__version__,
        python=platform.python_version(),
        os=platform.system(),
        machine=platform.machine(),
        elapsed_seconds=round(time.perf_counter() - t0, 3),
        dpi=None if a.no_figures else a.dpi,
        input_sha256=inputs,
        packages={n: importlib.metadata.version(n) for n in packages},
        output_sha256={f.relative_to(dest).as_posix(): digest(f) for f in results},
    )
    (dest / "validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    merges = ", ".join(f"{v:.2f}" for v in report["merge_distances"])
    print(
        f"PASS | {report['blocks']} blocks | {report['hotspots']} hotspots | "
        f"{report['contrasts']} contrasts | merge heights {merges} | {report['elapsed_seconds']} s"
    )


if __name__ == "__main__":
    if sys.version_info < (3, 12):
        raise SystemExit("Use Python 3.12 with requirements.txt.")
    main()
