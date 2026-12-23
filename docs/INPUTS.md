# Input data and provenance

## Study records

Analysis starts at the 2025 CAUPD micro-location assessment, a cross-sectional block table. It supplies the four local agglomeration grades and environmental indices. The provider integrated enterprise registers, points of interest and Getis–Ord Gi* statistics upstream. The spatial weights, neighborhood parameters, entity geocoding, individual trajectories and original block polygons are outside this release. No step here estimates those grades from counts. See [data provenance](../DATA_AVAILABILITY.md) for the provider and original file inventory.

The study reader uses only 21 of the 103 columns in the export. One row represents one block. The three key columns and the 18 numeric columns below are required in a UTF-8 comma-separated file with a header. A UTF-8 byte-order mark is accepted. Field names are case-sensitive.

| Field | Meaning and treatment |
| --- | --- |
| `OBJECTID` | Unique record identifier, also used with city to join the case crosswalk |
| `DSMC` | City name. This is the grouping key, after trimming whitespace |
| `ZYDLX` | Predominant land-use class of the whole block, after trimming whitespace |
| `JFMJ` | Block area in m². Positive area enters log area and the density denominator |
| `QYSL` | Registered firms. Firm density is this count divided by area and multiplied by 1,000,000 |
| `JZMD`, `PJJZGD`, `MRJL` | Building footprint ratio, estimated mean height in metres and estimated gross FAR. Retain `MRJL` for the FAR analysis only if all three values exceed zero |
| `YDHHD` | Planar land-use Shannon entropy. Replace the three negative near-zero study values with zero |
| `DTFGBL` | Metro population coverage in the provider's percentage units. Preserve the recorded precision before ranking |
| `SYSSDYX` | Commercial diversity index, as provided |
| `距离公共中心距离` | Distance to the nearest public centre in metres. Divide by 1,000 for kilometres. Ascending ranks measure greater distance |
| `LWMD` | Street length per unit area in m/m². Multiply by 1,000 for km/km² in Section 5 |
| `知识热点`, `知识主体` | K, knowledge production. Grade and entity count |
| `服务热点`, `服务主体` | S, business incubation. Grade and entity count |
| `产业热点`, `产业主体` | R, technological R&D. Grade and entity count |
| `应用热点`, `应用主体` | A, industrial application. Grade and entity count |

The reader checks unique nonempty IDs, nonempty cities, finite observed numbers, grades in {−1, 0, 1, 2, 3} and nonnegative integer counts. Empty cells, whitespace-only numeric cells and `<Null>` denote missing values. Required grades and entity counts must be present. Each outcome uses its own available sample. Zero values are meaningful except under the specified positivity rules.

The original metro field contains 2,087 entries just above 100 with a maximum of approximately 100.000111. Ranking the stored values retains the study's tie structure. The metro ranks exclude Haikou, Lhasa, Xining and Yinchuan, where coverage is constant. The normal-score function also checks city variation in commercial diversity and distance. All 41 cities pass for these two outcomes.

| Outcome | Valid ranked blocks | Cities | Fitted blocks | Fitted cities | Fitted city × land-use cells |
| --- | ---: | ---: | ---: | ---: | ---: |
| Firm density | 32,720 | 41 | 2,864 | 27 | 47 |
| Gross FAR | 27,915 | 41 | 2,788 | 27 | 46 |
| Land-use entropy | 32,720 | 41 | 2,864 | 27 | 47 |
| Metro coverage | 31,930 | 37 | 2,864 | 27 | 47 |
| Commercial diversity | 32,720 | 41 | 2,864 | 27 | 47 |
| Distance | 32,720 | 41 | 2,864 | 27 | 47 |

Table 3 percentages use every block in the row as the denominator, including minor land uses. The model uses exactly `城镇住宅用地` (residential), `商业服务业设施用地` (commercial-service) and `工业用地` (industrial), in that order. `高教用地` (higher education) is separately tabulated. Each stage indicator equals 1 at grade ≥2. Overall hotspots are their union, and a multi-label block has at least two active labels. Entity capture for activity t uses the number of t entities in **any** hotspot divided by all t entities.

## Cleaned and model-ready data

The five files in [data/processed](../data/processed/) are rebuilt by [preparation.py](../src/preparation.py). Use OBJECTID as the unique block key. Whitespace-only land designations become missing. The 51 such records remain in the descriptive denominators.

| File | Records | Columns and interpretation |
| --- | ---: | --- |
| `blocks_clean.csv` | 32,720 | `city` and `land` are trimmed DSMC and ZYDLX. JFMJ is area in square metres. `log_area` is its natural logarithm. K, S, R, A are binary indicators. `labels` is their sum. `hotspot` flags any label and `multiple` flags at least two. `far_valid` and `entropy_adjusted` record the two cleaning decisions. Road density is in km/km². |
| `city_crosswalk.csv` | 41 | Links the sample and map codes to the original Chinese city classification. Join on DSMC and 城市. |
| `case_crosswalk.csv` | 23 | Expands the five ID columns of each case row. Rows and columns start at 1 in the source sheet. The two records flagged `used_for_road_density` enter Section 5. |
| `model_input.csv` | 2,864 | Identifier plus 13 inputs. The four labels and natural log area are centered inside each fitted design. Missing z values mark exclusion from that outcome. Retain row order for replication. |
| `pair_membership.csv` | 35,933 | One row per included block, outcome and pair. Side identifies the observed focal label. Counts overlap across pairs and outcomes. Join OBJECTID to the clean table to recover city, land and other labels. |

For each of `firm`, `far`, `mix`, `metro`, `shops_div`, `dist`, the clean table contains the analytical value, its percentile with prefix `pct_`, its normal score with prefix `z_` and the model inclusion flag with prefix `fit_`. Binary flags use 1 for inclusion or presence and 0 otherwise. Missing values in the processed files are empty. Firm density is firms/km², gross FAR is a ratio, mix is entropy, metro is percent, commercial diversity is a provider index and distance is km. See [the bilingual dictionary](variables.csv) for the 103 original names in order, field descriptions, 21 analysis rules and missing-value counts. Fields without source-defined units are left unspecified.

The 2,864-row model input retains the full-sample normal scores. For the FAR model, 2,788 values are present. Compute ranks on all valid blocks of each city before filtering to a fitted sample.

## Synthetic example

`generate_demo.py` creates 408 fictional blocks in three generic cities from NumPy seed 20261211. The design intentionally includes multi-label and reference blocks, the three model land uses, higher education, excluded building observations, negative near-zero entropy and a city with constant metro coverage. Values are simulated from specified distributions. The included file is independent of the institutional data. Its effect sizes have no empirical interpretation.

## Study city and geographic inputs

`data/cities.csv` contains 41 lookup rows extracted from the project's study-city GeoPackage. `city_zh` matches DSMC, `city` is the manuscript's English name, `code` is the study city code, and `map_code` joins to the prefecture or municipality boundary code. The four municipalities use their municipality codes for the geometry. Region follows the four-region classification in the [National Bureau of Statistics regional division](https://www.stats.gov.cn/sj/ndsj/2025/html/note.htm). Administrative group and size tier are listed in the city lookup. Longitude and latitude are geographic point coordinates in decimal degrees (WGS84). GeoNames identifiers retain the gazetteer attribution from the project. See [GeoNames](https://www.geonames.org/). The lookup contains no study outcome counts.

The main map uses early-2024 national, provincial, prefectural and South China Sea line layers. Map windows use Albers equal-area conic on WGS84, central meridian 105° E, standard parallels 25° N and 47° N, origin latitude 0°. The included PNGs contain display backgrounds and city masks. Their class colours and point symbols are assigned at run time. `data/maps/points.csv` supplies projected point coordinates (`x`, `y`), polygon label anchors (`ax`, `ay`) in metres and a mask index (`slot`). Zero is the background in an indexed layer. `layers.json` records projection, display extents, geodesic scale bars and original layer digests. The original vector datasets are excluded.

### Optional rebuild of map backgrounds

With authorized access to the original boundary folders, install the additional geospatial dependencies and run the following from the package root.

```bash
python -m pip install -r requirements-geo.txt
python prepare_maps.py --boundaries "/path/to/2024_boundary_folder" --out rebuilt_maps
python run.py replay --maps rebuilt_maps --out geographic_replay
```

The boundary folder must contain one shapefile in each of `国界`, `九段线`, `*省级边界` and `*地市级边界`, together with the associated SHX, DBF, PRJ and encoding files. The prefecture join field is `区划码`. The optional script recreates all 13 display files. It requires no empirical block observations. All quantitative analysis and the default map redraw work with the supplied display layers.
