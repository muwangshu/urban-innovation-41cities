# Data availability

The complete block-level input to this study is available in [blocks.csv](data/raw/blocks.csv). It contains all 32,720 records and 103 source fields from the 2025 micro-location assessment compiled by the China Academy of Urban Planning and Design (CAUPD). Public sharing of these data on GitHub was authorized by CAUPD. No application or separate credentials are needed to run the study.

## What the source files contain

The five worksheet exports preserve every row and column of the three source workbooks, including original field names, blank cells and source null markers. They are UTF-8 CSV files with a byte-order mark. The workbook containers, editorial metadata and formatting are omitted. All five exports were compared cell by cell with the source workbooks. A separate table preserves the hyperlinks in the case workbook.

| Input | Source and purpose |
| --- | --- |
| [Blocks](data/raw/blocks.csv) and [source definitions](data/raw/block_fields.csv) | `微观区位计算结果.xlsx`, sheets `Sheet1` and `字段名称`. One observation per block and a record of each source field. |
| [City types](data/raw/city_types.csv) | `城市类型_更新.xlsx`, sheet `Sheet1`. A 695-row national lookup. Only the 41 matched cities enter this study. |
| [Case sources](data/raw/case_sources.csv), [links](data/raw/case_source_links.csv) and [case IDs](data/raw/case_ids.csv) | `案例街区.xlsx`, sheets `Sheet1` and `Sheet2`. The source notes include candidate sites. Only the two assigned Caohejing blocks enter the case calculation. |
| [City metadata](data/cities.csv) | Names, codes, regions, size categories and representative coordinates for the 41 study cities. This lookup supports city summaries and figures. |

The main source is CAUPD (2025), *2025 China urban prosperity and vitality assessment report* (in Chinese), together with the associated block-level assessment dataset. The assessment combines source layers with different dates. The suffixes 21 and 23 identify 2021 and 2023 where specified in the provider dictionary.

The provider compiled business registers, points of interest and Getis–Ord Gi* results before delivering the block table. The study starts from those delivered grades and indicator values. The provider's individual register records, geocoding pipeline, Gi* spatial weights and neighborhood settings were outside the supplied dataset. The public code implements the subsequent grade threshold, sample selection, transformations and estimation.

## From inputs to results

The [processed files](data/processed/) include cleaned outcomes and validity indicators for every block, both crosswalks, the fitted model input and the observation-level comparison memberships. The [result tables](source_data/) contain descriptive summaries, fitted estimates, support counts, distance and linkage tables, and quantitative case evidence. [Methods](docs/METHODS.md) and [results](docs/RESULTS.md) document the analysis.

The study uses the early-2024 administrative division layers for map display only. The display rasters, city masks, coordinates and projection parameters in [data/maps](data/maps/) reproduce both maps offline. The original third-party shapefiles are omitted because their distribution terms are separate from CAUPD's authorization. With independently obtained source vectors, [prepare_maps.py](prepare_maps.py) can rebuild the display layers. No raw boundary file or block geometry is needed to estimate the models.

The [file inventory](docs/manifest.csv) records the dimensions, role and checksum of each research data file. The [release checksums](SHA256SUMS) cover the repository files. The [verification notes](docs/VERIFICATION.md) explain how to check them.
