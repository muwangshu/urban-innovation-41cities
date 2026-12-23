# Urban innovation across 41 Chinese cities

This repository provides the data, Python code and supporting documentation for peer review of **Beyond Planar Mixed-Use and Soft-vs-Hard Dichotomies: Block-Level Differentiation of Urban Innovation Activities across 41 Chinese Cities** by Changfeng Li, Yingjie Hu and Wangshu Mu.

The analysis covers 32,720 urban blocks. Four overlapping labels identify knowledge production, business incubation, technological R&D and industrial application. Six Bayesian multilevel models compare the built environments of these activities within cities and predominant land uses.

The repository includes the complete 103-field source table, cleaned observations, model inputs, 19 reference tables and the scripts for all five figures. All files needed to reproduce the 41-city statistical analysis are included.

## Reproduce the study

Download the entire repository and extract it, or clone it with Git. Open a terminal at the repository root. Use Python 3.12 in a new environment. The first dependency installation needs internet access. All analysis steps then run offline.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe verify_files.py
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py full
```

**macOS or Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python verify_files.py
python -m pip install -r requirements.txt
python run.py full
```

The default run regenerates the cleaned data, estimates all six models, calculates 36 contrasts and draws Figs. 1–5. It checks outputs against the archived tables and writes a new directory under `runs/`. See `validation.json` for the comparison results, environment and hashes. Expect the last line to include:

```text
PASS | 32720 blocks | 4715 hotspots | 36 contrasts | merge heights 5.33, 6.36, 7.89
```

Tested on Windows x86-64 with CPython 3.12.12. A full run on the test computer took about one minute. The commands below use `python` for the environment's interpreter.

| Task | Command | What is estimated |
| --- | --- | --- |
| Full replication | `python run.py full` | Starts with the 32,720 source records and the city classification |
| Numerical results only | `python run.py full --no-figures` | Same fit and tables, without plotting |
| Model replication | `python refit.py` | Starts with the 2,864-row fitted sample and recomputes Figs. 4–5 statistics |
| Check archived summaries | `python run.py replay` | Uses the supplied posterior estimates, reclusters and redraws all figures |
| Run unit tests | `python -m unittest discover -s tests -v` | Checks label coding, ranks, model implementation and output validation |
| Check numerical integration | `python check_quadrature.py` | Compares posterior means of the shrinkage scale at 80 and 160 nodes |
| Try fictional data | `python run.py demo` | Uses 408 simulated blocks and fewer draws |

## Find the evidence

| Question | Start here |
| --- | --- |
| Which records were used? | [Raw block table](data/raw/blocks.csv) · [Source inventory](docs/manifest.csv) · [Data provenance](DATA_AVAILABILITY.md) |
| How were variables defined? | [103-field dictionary](docs/variables.csv) · [Input and coding guide](docs/INPUTS.md) |
| Which blocks entered each comparison? | [Cleaned data](data/processed/blocks_clean.csv) · [Model input](data/processed/model_input.csv) · [Pair membership](data/processed/pair_membership.csv) |
| How were contrasts computed? | [Methods and equations](docs/METHODS.md) · [Model code](src/analysis.py) · [Posterior calculations](src/posterior.py) |
| Which outputs support the quantitative findings? | [Result index](docs/RESULTS.md) · [Reference tables](source_data/) · [Validation](docs/VERIFICATION.md) |

For citation and permitted uses, see [CITATION.cff](CITATION.cff) and [rights and attribution](RIGHTS.md).
