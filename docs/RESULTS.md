# Results and supporting material

The 20 files under [source_data](../source_data/) are the numerical benchmarks. A full run creates a fresh set in `tables/`, checks them against these benchmarks and draws Figs. 1–5. Figure numbers follow the manuscript. The new renderings retain the quantitative content. Map annotation positions, fonts and layout may differ.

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
| Section 5 and Table 4 | `case_evidence.csv` and references below | The two quantitative street-network measures use distinct sources. |

Table 1 presents the theoretical expectations. Table 4 integrates the empirical comparisons and case evidence into planning recommendations. These are interpretive tables. The quantitative evidence comes from Table 3, Figs. 2–5 and the case sources.

## Case evidence

- **Shanghai Caohejing.** In the source assignments, cells C7 and D7 identify blocks 18931 and 18942. The calculation in `src/tables.py` weights 1,000 × LWMD by JFMJ and gives 24.5627 km/km², reported as 24.6. Sources for the renewal context include [Shu (2026)](https://www.shanghai.gov.cn/nw4411/20260814/f8308e7f948247e892a4e8726d3b73b1.html) and the [Xuhui district plan (2026)](https://www.xuhui.gov.cn/zhengwu/ztzl/ybld/2026/209/542950.html).
- **Shanghai Silicon Alley.** The value of 30.9 km/km² comes directly from CAUPD (2025), *2025 China urban prosperity and vitality assessment report*, p. 35. The code records its provenance alongside the block estimate. Supporting sources include the [Changning action plan (2023)](https://www.shanghai.gov.cn/nw12344/20231212/6222fd1fe13340898abaadc0e8273025.html) and [Gan (2024)](https://www.shcn.gov.cn/col3991/20240812/1264572.html).
- **Hefei China Speech Valley.** The account of shared testing facilities draws on CAUPD (2025) and [Luo (2024)](https://paper.people.com.cn/rmrb/html/2024-05/16/nw.D110000renmrb_20240516_1-02.htm). The study uses this case as documentary evidence.

## Implementation

`src/inputs.py` and `src/preparation.py` implement coding, cleaning and sample membership. `src/tables.py` generates the descriptive evidence. `src/posterior.py` and `src/analysis.py` estimate the posteriors, simulate contrasts and cluster the activities. `src/study_map.py`, `src/opening.py` and `src/figures.py` draw the five figures. `src/validate.py` checks outputs and supports aggregate replay.
