# Census indicators (BBS Population and Housing Census 2022)

Built by `Analysis/Python/01_rebuild_bbs2022_dataset.py` from the eight District Reports of the Population and Housing Census
2022 (Bangladesh Bureau of Statistics, 2024; reference time 15 June 2022). The PDFs are public (https://bbs.gov.bd) and are
not included.

## Files
| File | Content |
|---|---|
| `Final_Dataset_BBS2022_Rebuilt.csv` | 654 analysis units (key `GID_4`): population, households, area, PD and the eight census indicators |
| `Crosswalk_GIS_to_BBS2022.csv` | every allocation of a census unit to a GADM polygon, with its share and the rule used |
| `BBS2022_Units_Parsed.csv` | the 663 census units used (unions, paurashavas, city-ward rows) with raw values |

## Indicator definitions
| Code | Definition | BBS table |
|---|---|---|
| HHS | Average size of general households | HH 11 |
| HQ | % of general households with a non-permanent floor (wood/bamboo, soil/mud, other) | HH 01 |
| DT | % of the population living in institutional and other (floating) households | Table 02 |
| NWR | % of the population aged 5+ reported as "do not work" | P12 |
| WU | % of households whose main drinking water is neither tap nor tube-well | HH 06 |
| LR | Literacy rate of the population aged 15+ | P08 |
| FE | % of the population aged 15+ without an account in a financial institution | P16 |
| EP | % of households with no electricity connection | HH 09 |

Units built from several census units use household-weighted means (HHS, HQ, WU, EP) or population-weighted means (DT, NWR, LR, FE).

## Matching census units to polygons
- **Coverage.** All 629 unions and paurashavas and all 34 city-ward rows are allocated. The total is 20,353,116 people, the census total of the division.
- **Name matches.** 539 units match by exact (normalised) name and 77 by verified spelling variants.
- **New units.** Census units created after the GADM boundaries were added to the polygon they were carved from.
- **Split units.** Units split between polygons were shared by area (Bogura Paurashava, Shajahanpur part; Rajshahi City wards 10 and 18).
- **Wards without a polygon.** Rajshahi City ward 2 has no polygon and was joined to ward 1. Ward 4 has none either and was split by area between wards 3 and 5.
- **Missing value.** Table HH 09 omits Tilna Union (Sapahar), so its EP takes the Sapahar upazila value.

## Known limitation
- **Outdated boundaries.** Some GADM polygons pre-date the 2022 boundaries, so a few dense units have very small polygons. For example, Bogra Paurashava is 5.4 km² for 422,969 people.
- **Effect on results.** Excluding these units does not change the ranking (see `results/Sensitivity/Robustness_Data_Choices.csv`).
