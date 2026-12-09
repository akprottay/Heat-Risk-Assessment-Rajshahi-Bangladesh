# Heat risk of the 654 unions of Rajshahi Division, Bangladesh

Data, code, maps and results of the article

> Prottay AK, Paul V, Chamok SH. *Heat Risk Assessment at Union Level Using Multiplicative Hazard-Exposure-Vulnerability
> Framework Integrating Remote Sensing and Socio-Economic Data.* Discover Hazards.

Archived version: [10.5281/zenodo.25019829](https://doi.org/10.5281/zenodo.25019829) · GitHub: https://github.com/akprottay/Heat-Risk-Assessment-Rajshahi-Bangladesh. Code: MIT licence; data and results: CC BY 4.0 (see [Licence](#licence)).

---

## Contents
- [Overview](#overview)
- [Method](#method)
- [Results and findings](#results-and-findings)
- [Repository structure](#repository-structure)
- [Reproducing the results](#reproducing-the-results)
- [Figures and tables](#figures-and-tables)
- [Licence](#licence) · [Citation](#citation)

## Overview
Extreme heat is a growing hazard in Bangladesh, and Rajshahi Division in the north-west is its most heatwave-prone
region. Earlier heat-risk maps stopped at districts or at the largest cities. This study maps heat risk for every
**union, paurashava (municipality) and city ward (654 units with 20.4 million people)** so that
adaptation can be targeted where people live.

<p align="center"><img src="Maps_Figures/Fig01_Study_Area.png" width="820" alt="Study area"></p>
<p align="center"><sub><b>Fig. 1</b> Study area: (a) the 654 analysis units of Rajshahi Division and its eight districts; (b, c) location in South Asia and Bangladesh.</sub></p>

## Method
Heat risk follows the IPCC hazard–exposure–vulnerability framework and is the product of its components:

**HR = H × E × V**, with **V = [S + (1 − AC)] / 2**

| Component | Indicators | Data |
|---|---|---|
| Hazard (H) | Urban Thermal Field Variance Index (UTFVI) of daytime land surface temperature, mean of the March–May seasons 2022–2026 | VIIRS S-NPP VNP21A1D, 1 km |
| Exposure (E) | population density; building-footprint cover | BBS Census 2022; Google Open Buildings v3 |
| Sensitivity (S) | household size; non-permanent housing; institutional/floating population; non-working population; unsafe drinking water | BBS Census 2022 |
| Adaptive capacity (AC) | literacy; NDVI; MNDWI; (−) financial exclusion; (−) households without electricity; (−) distance to health facilities | BBS Census 2022; Sentinel-2; OpenStreetMap + WorldPop |

Every indicator is min–max normalised across the 654 units and weighted equally within its component; units are put
into five classes by Fisher–Jenks natural breaks. The result is tested in four ways:

1. **Sensitivity and uncertainty:** nine weighting (equal, PCA, entropy) × aggregation (multiplicative, geometric,
   additive) models, 1,000 Monte Carlo weight sets (seed 42) and twelve alternative data choices (other hazard years,
   Landsat 30 m hazard, NDBI in exposure, adaptive capacity without NDVI or without NDVI and MNDWI, exclusion of small,
   watery or low-observation units).
2. **Hot-spot certainty:** a unit is a *robust* hot spot if it ranks in the top 20 % in ≥ 90 % of the Monte Carlo runs
   and in at least 7 of the 9 models, and a *probable* hot spot if it is not robust but does so in ≥ 50 % of the runs or in
   at least 5 models.
3. **Spatial clustering:** Global Moran's I and local Moran (LISA), Queen contiguity, 999 permutations, FDR correction.
4. **Comparison with independent data** not used to build the index: the 2022 poverty map, Meta's Relative Wealth
   Index, ERA5-Land air temperature and Bangladesh Meteorological Department stations.

<p align="center"><img src="Maps_Figures/Fig02_Framework.png" width="820" alt="Methodological framework"></p>
<p align="center"><sub><b>Fig. 2</b> Methodological framework.</sub></p>

## Results and findings
**1. Heat risk is concentrated.** 69 units, home to 2.71 million people (13.3 %), are in the High or
Very-high class. All ten Very-high units are wards of Rajshahi City.

| Class | HR range | Units | Population | Population (%) |
| --- | :---: | ---: | ---: | ---: |
| Very low | 0.000–0.095 | 315 | 8,559,786 | 42.1 |
| Low | 0.095–0.200 | 181 | 5,777,870 | 28.4 |
| Moderate | 0.203–0.323 | 89 | 3,308,778 | 16.3 |
| High | 0.328–0.495 | 59 | 2,537,948 | 12.5 |
| Very high | 0.526–1.000 | 10 | 168,734 | 0.8 |

<p align="center"><img src="Maps_Figures/Fig03_Heat_Risk_Components.png" width="820" alt="Hazard, exposure, vulnerability and heat risk"></p>
<p align="center"><sub><b>Fig. 3</b> (a) Hazard, (b) exposure, (c) vulnerability and (d) heat-risk classes of the 654 units.</sub></p>

**2. Two kinds of high-risk places.** Besides the dense, hot city core, a second group of high-risk units lies on the
Padma and Jamuna chars and in the Barind, where heat meets high vulnerability rather than dense exposure. Five hot-spot
types call for different adaptation measures:

| Type | Units | Population | H pct. | E pct. | V pct. | Day LST (°C) | Example units |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| T1 City core | 30 | 553,288 | 94.6 | 97.6 | 20.9 | 38.4 | Ward No-11 (Boalia); Ward No-13 (Boalia) |
| T2 Town centres | 20 | 1,716,275 | 80.4 | 89.7 | 59.8 | 36.3 | Sujanagar Paurashava (Sujanagar); Bogura Paurashava (Bogura Sadar) |
| T3 River and char unions | 30 | 825,320 | 92.3 | 18.5 | 93.9 | 37.7 | Omarpur (Chauhali); Kaijuri (Shahjadpur) |
| T4 Peri-urban unions | 26 | 1,160,134 | 81.7 | 80.6 | 72.4 | 36.4 | Ataikola (Pabna Sadar); Hemayetpur (Pabna Sadar) |
| T5 Rural heat–poverty unions | 38 | 1,146,168 | 83.3 | 32.3 | 89.8 | 36.5 | Tentulia (Porsha); Sadullahpur (Pabna Sadar) |

<sub>H, E, V pct.: mean percentile of the component across the units of each type.</sub>

**3. Risk is strongly clustered.** Global Moran's I of HR is 0.69 (p = 0.001); LISA finds
107 High-High units, around Rajshahi City, Pabna and Chapainawabganj, and 190 Low-Low units.

<p align="center"><img src="Maps_Figures/Fig05_LISA_Clusters.png" width="820" alt="LISA clusters"></p>
<p align="center"><sub><b>Fig. 5</b> (a) LISA clusters of heat risk and (b) their pseudo p-values (999 permutations).</sub></p>

**4. The ranking is robust.** The nine models agree with the baseline ranking at Spearman ρ = 0.91–1.00,
and the twelve data choices at ρ = 0.89–1.00. 62 units
(2.80 million people) are robust hot spots and 82 more are probable hot spots.
The hazard explains 68 % of the variance of log HR, exposure 12 % and vulnerability
21 %, so vulnerability is also mapped on its own (Fig. 3c, Fig. S1).

<p align="center"><img src="Maps_Figures/Fig07_Hotspot_Certainty.png" width="560" alt="Hot-spot certainty"></p>
<p align="center"><sub><b>Fig. 7</b> Certainty of heat-risk hot spots across nine models and 1,000 Monte Carlo weight sets.</sub></p>

**The ten units with the highest heat risk**

| Rank | Unit | Upazila/thana | District | H | E | V | HR | LISA | Certainty |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 | Ward No-11 | Boalia | Rajshahi | 0.85 | 0.96 | 0.46 | 1.00 | High-High | robust hot spot |
| 2 | Ward No-13 | Boalia | Rajshahi | 0.84 | 0.88 | 0.43 | 0.68 | High-High | robust hot spot |
| 3 | Ward No-12 | Boalia | Rajshahi | 0.65 | 0.92 | 0.45 | 0.68 | High-High | robust hot spot |
| 4 | Ward No-09 | Boalia | Rajshahi | 0.63 | 0.90 | 0.45 | 0.65 | High-High | robust hot spot |
| 5 | Ward No-19 | Boalia | Rajshahi | 0.72 | 0.80 | 0.44 | 0.62 | High-High | robust hot spot |
| 6 | Ward No-18 (part) | Boalia | Rajshahi | 0.80 | 0.84 | 0.43 | 0.61 | High-High | robust hot spot |
| 7 | Ward No-06 | Rajpara | Rajshahi | 0.78 | 0.88 | 0.42 | 0.59 | High-High | robust hot spot |
| 8 | Ward No-30 | Matihar | Rajshahi | 0.57 | 0.66 | 0.49 | 0.58 | High-High | robust hot spot |
| 9 | Ward No-10 (part) | Boalia | Rajshahi | 0.84 | 0.86 | 0.41 | 0.57 | High-High | robust hot spot |
| 10 | Ward No-03 | Rajpara | Rajshahi | 0.80 | 0.91 | 0.41 | 0.53 | High-High | robust hot spot |

**The ten upazilas/thanas with the highest population-weighted heat risk** (map: Fig. 4)

| Rank | Upazila/thana | District | Units | Population | Mean HR (pop.-weighted) | Pop. in High/Very high (%) | Robust hot spots |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Matihar | Rajshahi | 3 | 77,573 | 0.457 | 78 | 2 |
| 2 | Rajpara | Rajshahi | 6 | 140,335 | 0.452 | 89 | 3 |
| 3 | Boalia | Rajshahi | 19 | 287,275 | 0.424 | 69 | 8 |
| 4 | Shah Makhdum | Rajshahi | 2 | 48,105 | 0.400 | 100 | 1 |
| 5 | Chauhali | Sirajganj | 7 | 138,061 | 0.332 | 46 | 1 |
| 6 | Pabna Sadar | Pabna | 11 | 711,588 | 0.330 | 47 | 6 |
| 7 | Bera | Pabna | 10 | 301,494 | 0.318 | 45 | 4 |
| 8 | Santhia | Pabna | 11 | 410,767 | 0.311 | 40 | 7 |
| 9 | Chapainawabganj Sadar | Chapainawabganj | 15 | 583,475 | 0.293 | 27 | 5 |
| 10 | Bogura Sadar | Bogura | 12 | 657,790 | 0.290 | 64 | 1 |

**5. The components agree with independent data.** Vulnerability rises with poverty (ρ = 0.36) and falls with
wealth (ρ = −0.31); the satellite hazard follows ERA5-Land air temperature (ρ = 0.62).

| Independent data | Compared with | n | Spearman ρ | Expected sign | Supports |
| --- | --- | ---: | ---: | :---: | :---: |
| Poverty headcount 2022 (70 upazilas) | V | 70 | 0.36 | + | yes |
| Poverty headcount 2022 (70 upazilas) | AC | 70 | −0.49 | − | yes |
| Relative Wealth Index (654 units) | V | 654 | −0.31 | − | yes |
| Relative Wealth Index (654 units) | AC | 654 | 0.49 | + | yes |
| ERA5-Land max. air temperature (177 cells) | VIIRS day LST 2026 | 177 | 0.62 | + | yes |
| BMD station max. temperature (6 stations) | host-upazila LST 2026 | 6 | 0.54 | + | direction only |

<sub>Supports: expected sign and p < 0.05; *direction only*: expected sign in the descriptive six-station comparison.</sub>

## Repository structure
```
Heat-Risk-Assessment-Rajshahi-Bangladesh/
├── README.md, LICENSE, CITATION.cff, environment.yml
├── Data/
│   ├── GIS/            Natural Earth basemap; boundaries/ and Layers/ are made by the scripts (GADM, not shared)
│   ├── Raster/         Earth Engine rasters (GeoTIFF; Zenodo archive only) and the health facilities used
│   └── Excel_Sheets/
│       ├── Analysis_Dataset.xlsx         654 units × all indicators, with the data dictionary
│       ├── Unit_Results_654_Units.xlsx   results for every unit (Supplementary Data 1)
│       ├── Result_Tables.xlsx            every result table, one sheet each, indexed to the article
│       ├── Inputs/     CSV read by the code: census (Census_BBS2022), Earth Engine exports, validation data
│       └── Results/    CSV written by the code: Tables, Sensitivity, Spatial, Supplementary, Manuscript_Items
├── Analysis/
│   ├── GEE/            Google Earth Engine scripts (satellite indicators, unit means, rasters)
│   └── Python/         Python scripts 00–15 (dataset, index, sensitivity, clustering, validation, maps, tables)
├── Maps_Figures/       Figs. 1–8 and S1–S4 (PNG, 600 dpi)
└── docs/data_sources.md   source, period and licence of every dataset
```
Each folder in `Data/` has its own README.

## Reproducing the results
1. **Environment**
   ```
   conda env create -f environment.yml
   conda activate rajshahi-heat-risk
   ```
2. **Boundaries** (GADM may not be redistributed):
   ```
   python Analysis/Python/00a_get_boundaries.py
   ```
3. **Analysis**, from the repository root:
   ```
   python Analysis/Python/02_assemble_analysis_dataset.py
   python Analysis/Python/03_hazard_stability.py
   python Analysis/Python/04_risk_index.py
   python Analysis/Python/05_sensitivity.py            # 1,000 Monte Carlo runs, seed 42
   python Analysis/Python/06_spatial_autocorrelation.py
   python Analysis/Python/07_validation.py
   python Analysis/Python/08_figures.py
   python Analysis/Python/09_framework_figure.py
   python Analysis/Python/10_supplement_tables_figures.py
   python Analysis/Python/12_supplementary_data_xlsx.py
   python Analysis/Python/13_manuscript_items.py
   python Analysis/Python/14_excel_workbooks.py
   python Analysis/Python/15_gis_layers.py             # optional: GIS layers in Data/GIS/Layers/
   ```
   The scripts overwrite `Data/Excel_Sheets/Results/`, the workbooks and `Maps_Figures/`; together they take about two
   minutes and reproduce every result table exactly.
4. **Optional: re-create the inputs.**
   - *Earth Engine:* upload `Rajshahi_UL` (step 2) as an asset, set `UNITS_ASSET` at the top of each script in
     `Analysis/GEE/`, run it in the Code Editor and copy the CSV exports to `Data/Excel_Sheets/Inputs/Earth_Engine/`.
   - *Census:* `01_rebuild_bbs2022_dataset.py` reads the eight BBS District Report PDFs (public, not included) from
     `Data/BBS_2022_District_Report/`.
   - *Validation data:* `00_fetch_validation_data.py` downloads them again.

## Figures and tables
| Article | File |
|---|---|
| Fig. 1 Study area | [`Maps_Figures/Fig01_Study_Area.png`](Maps_Figures/Fig01_Study_Area.png) |
| Fig. 2 Methodological framework | [`Maps_Figures/Fig02_Framework.png`](Maps_Figures/Fig02_Framework.png) |
| Fig. 3 Hazard, exposure, vulnerability, heat risk | [`Maps_Figures/Fig03_Heat_Risk_Components.png`](Maps_Figures/Fig03_Heat_Risk_Components.png) |
| Fig. 4 Heat risk by upazila/thana | [`Maps_Figures/Fig04_Upazila_Heat_Risk.png`](Maps_Figures/Fig04_Upazila_Heat_Risk.png) |
| Fig. 5 LISA clusters | [`Maps_Figures/Fig05_LISA_Clusters.png`](Maps_Figures/Fig05_LISA_Clusters.png) |
| Fig. 6 Sensitivity of the ranking | [`Maps_Figures/Fig06_Sensitivity.png`](Maps_Figures/Fig06_Sensitivity.png) |
| Fig. 7 Hot-spot certainty | [`Maps_Figures/Fig07_Hotspot_Certainty.png`](Maps_Figures/Fig07_Hotspot_Certainty.png) |
| Fig. 8 Comparison with independent data | [`Maps_Figures/Fig08_Validation.png`](Maps_Figures/Fig08_Validation.png) |
| Figs. S1–S4 | `Maps_Figures/FigS1_…` – `FigS4_…` |
| Tables 4–10, S3–S22 | `Data/Excel_Sheets/Result_Tables.xlsx` (sheet *Index* names the table of each sheet) |
| Supplementary Data 1 | `Data/Excel_Sheets/Unit_Results_654_Units.xlsx` |

## Licence
Code: MIT. Data and results: CC BY 4.0, except where a source licence applies: the Relative Wealth Index column is
CC BY-NC 4.0 and OpenStreetMap-derived values are ODbL (see `LICENSE` and `docs/data_sources.md`). GADM boundaries are
not redistributed.

## Citation
If you use this code or data, please cite the article and the archived repository:

**Article** (under review):
Prottay AK, Paul V, Chamok SH. Heat risk assessment at union level using a multiplicative hazard–exposure–vulnerability
framework integrating remote sensing and socio-economic data. Discover Hazards (under review).

**Data and code:**
Prottay AK, Paul V, Chamok SH. Heat-Risk-Assessment-Rajshahi-Bangladesh: data and code for a union-level heat-risk
assessment of Rajshahi Division, Bangladesh (version 1.0.0). Zenodo; 2026. https://doi.org/10.5281/zenodo.25019829

GitHub: https://github.com/akprottay/Heat-Risk-Assessment-Rajshahi-Bangladesh. Machine-readable citation metadata are in
`CITATION.cff` (GitHub shows them under "Cite this repository").
