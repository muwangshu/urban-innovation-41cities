# Results and supporting material

The 19 files under [source_data](../source_data/) are the numerical benchmarks. A full run creates a fresh set in `tables/`, checks them against these benchmarks and draws Figs. 1–5. Figure numbers follow the manuscript. The new renderings retain the quantitative content. Map annotation positions, fonts and layout may differ.

| Manuscript | Tables in source_data | Verification |
| --- | --- | --- |
| Section 3.1 and Fig. 1 | `fig1_cities.csv`, `city_profile.csv`, `city_totals.csv`, `regions.csv` | 41 cities and 29,820.9 km². The five bins contain cities with <250, 250–499, 500–999, 1,000–1,499 and ≥1,500 blocks. |
| Section 3.1 and Table 3 | `table3.csv`, `entity_capture.csv` | 32,720 blocks, 4,715 hotspots, 1,482 with multiple labels. The four entity capture percentages are 54.2, 65.3, 46.9 and 46.9 in K, S, R, A order. Counts include each entity type in the union of hotspots. |
| Table 2 | `sample_flow.csv` and [definitions](INPUTS.md) | Full denominators, valid values and cities with variation. |
| Fig. 2a–b | `fig2a_cities.csv`, `fig2b_overlap.csv` | City shares and 2,272, 889, 1,788 and 1,838 blocks for the four overlapping labels. |
| Fig. 2c | `fig2c_pooled.csv` | Raw and rank medians, rank quartiles and group sizes for the six outcomes. |
| Fig. 2d | `fig2d_cities.csv`, `fig2d_summary.csv` | 242 eligible city differences out of 246. The four missing differences concern constant metro coverage. |
| Fig. 3 | `fig3_quartiles.csv`, `fig3_density.csv` | 24 stage-by-indicator summaries and 2,400 kernel density coordinates. |
| Fig. 4 | `fig4_contrasts.csv`, `model_fits.csv`, `model_support.csv` | 36 posterior medians and 95% credible intervals. Each row uses left minus right. There are 749 eligible outcome-by-pair-by-cell records. |
| Fig. 5 | `fig5_distances.csv`, `fig5_merges.csv` | Average linkage on six RMSDs. R and A merge at 5.33, then S at 6.36 and K at 7.89. |

## Implementation

`src/inputs.py` and `src/preparation.py` implement coding, cleaning and sample membership. `src/tables.py` generates the descriptive evidence. `src/posterior.py` and `src/analysis.py` estimate the posteriors, simulate contrasts and cluster the activities. `src/study_map.py`, `src/opening.py` and `src/figures.py` draw the five figures. `src/validate.py` checks outputs and supports aggregate replay.
