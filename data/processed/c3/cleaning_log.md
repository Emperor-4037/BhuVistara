# C3 cleaning log

- LUS restricted to year >= 2014.
- Visakhapatanam spelling fixed.
- 2014-2021 rows use 13 parent districts; 2022-2023 rows are table-only, vintage 2022-26dist, never rolled up.
- Reporting-area jumps flagged in 2014, 2019 and 2020.
- West Godavari 2022-23 forest NULLs are retained.
- Aadhaar DILRMP columns are deliberately never emitted.
- Team-cleaned tables in data/cleaned Datasets feed survey, record-room, gender, ISFR forest, World Bank and ICRISAT indicators; cleaned_ror ror_linked_* columns are not emitted because they contradict the DILRMP map-linkage figures.
- ICRISAT crop series are state sums over 1966 district boundaries and are never mapped to the 13 districts.
- Census religion/caste columns are deliberately never emitted.
