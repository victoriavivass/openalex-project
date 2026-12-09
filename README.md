# Applieed Statistical Learning project : Big Tech fundings in computer science research:
# Dataset construction

The datasets are built locally from public sources.

The data files are stored in the group's Google Drive folder which has the same `data/processed` and `data/reference` structure.

## Shared datasets (data/processed)

| File | One row per | Used for |
|---|---|---|
| `papers.csv` / `papers.parquet` | computer science paper, 2014-2022 (about 90,000) | predicting whether a paper is in the top 10% most cited |
| `country_year.csv` / `country_year.parquet` | country (OECD + China) and year | regression of industry involvement on macro conditions |
| `papers_clean` / `country_year_clean` (csv and parquet) | same, cleaned | **use these for the analysis** (85,858 English papers, duplicates removed) |
| `codebook.md` | | what every column means, sources and missing values |
| `cleaning_notes.md` | | each cleaning step, why it was done and what it changed |

`data/reference/bigtech_institutions.csv` lists the Big Tech firms, their OpenAlex IDs and why
each candidate firm was kept or not.

Things to keep in mind when modelling:
- Columns starting with `outcome_` are measured after publication (citations). Never use them as predictors.
- Industry involvement is measured through author affiliations. Funding is only reported for part of the papers: use the funding columns together with `has_funding_info`.
- Macro variables are taken for the year before publication and vary only by country and year. Compare them with a model using country dummies before reading too much into them.

## Rebuilding the data

Requires Python 3 with requests, pandas and pyarrow (`python3 -m venv .venv` then `.venv/bin/pip install -r requirements.txt`). Run `scripts/run_all.py` to rebuild everything, or the scripts one by one in this order:

- `bigtech_list.py`: documents the Big Tech list
- `download_papers.py`: random sample of papers from OpenAlex (restarts where it stopped)
- `classify_funders.py`: classifies funders (company, government, nonprofit)
- `count_country_year.py`: counts by country and year on the whole OpenAlex database
- `download_macro.py`: OECD, IMF, World Bank, UNESCO and FRED indicators
- `build_datasets.py`: builds the shared files and the codebook
- `clean_datasets.py`: fills macro gaps, flags missing reference lists, keeps English papers, removes works published twice

`shared_settings.py` holds what all scripts share: folders, countries, years, the OpenAlex connection and the Big Tech list.

Note that OpenAlex gives a small free daily budget to requests without a key. A free key from
https://openalex.org/settings/api raises it: save it in a `.env` file at the project root as
`OPENALEX_API_KEY=...` (the file is personal, do not share it).
