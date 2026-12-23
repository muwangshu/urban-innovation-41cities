# Verification record

With Python 3.12.12 on Windows x86-64, the following checks were performed on version 1.0.0. The test environment is specified in [requirements.txt](../requirements.txt). Run commands from the repository root.

| Command | Result |
| --- | --- |
| `python verify_files.py` | Checks the original repository files against SHA256SUMS using the standard library. |
| `python run.py full` | Regenerated five processed datasets, 20 numerical result tables and five figures. All study table comparisons passed. |
| `python refit.py` | Independently started at the prepared model input, reproduced six model summaries, 749 support rows, 36 contrasts, six distances and three merges. |
| `python run.py replay` | Verified the 20 reference tables using the aggregate inputs. The supplied posterior summaries serve as inputs to clustering. |
| `python run.py demo` | 408 fictional blocks, 264 hotspots and merge distances 2.13, 8.51, 13.52. |
| `python -m unittest discover -s tests -v` | Passed tests for cleaning, missingness, rank direction, ties, overlapping labels, support thresholds, priors, posterior algebra and clustering. |
| `python check_quadrature.py` | Maximum absolute change in the posterior mean of the city shrinkage scale between 80 and 160 quadrature nodes was 1.14 × 10⁻⁹ across six outcomes. |

The full analysis starts from the 103-field block file. It verifies the raw CSV byte checksums before use. The analytical reader selects exactly 21 named fields. Numerical comparisons use absolute tolerance 10⁻⁶ and relative tolerance 10⁻¹⁰ for floating-point reference results. Keys, counts and categorical entries must agree. The fitted samples contain 2,788 blocks in 46 strata for estimated gross FAR and 2,864 in 47 strata for each other outcome. All six fits cover 27 cities. The membership file contains repeated observations across pairs and outcomes.

## Optional source checks

The paper itself and the author's working spreadsheets are unnecessary for reproduction. Two additional checks are available to anyone holding the source documents.

- `python check_paper.py --manuscript manuscript.docx` compares all 48 body cells of Table 3 at manuscript precision. All cells matched in the submitted version. Use `--tables path/to/run/tables` for newly computed results.
- `python verify_exports.py path/to/workbooks` uses openpyxl 3.1.5. It reads the saved values of all five worksheets, including empty cells, and compares them with the UTF-8 CSV exports. All five comparisons passed. The original filenames and publishing convention are documented in [data availability](../DATA_AVAILABILITY.md).

To test adapted data, use `python run.py custom --input new_blocks.csv`. The input needs all 21 analytical columns and enough observations to support every comparison. This mode checks internal consistency and uses generic city displays. It omits the study-specific mapping, source hashes and case calculations.
