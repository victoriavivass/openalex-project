# Does Big Tech involvement help predict highly cited computer-science papers?

Final project for **Applied Statistical Learning** (ENSAE).

**Authors:** María Victoria Vivas Gutiérrez, Charles Pyle, Alice Petillon

We ask whether the involvement of Big Tech firms (and of industry more generally) helps predict whether a
computer-science paper reaches the top 10% most cited papers of its year, once the team, the venue, the content
of the paper and its context (country, year) are taken into account. In the raw data, about 36% of the papers with
a Big Tech author are in the top 10%, against about 15% for the others. We build a dataset of 85,858 computer-science
papers (2014-2022) from OpenAlex, compare interpretable models (logistic regression, decision tree), ensembles
(random forest, gradient boosting) and a neural network, and use nested logistic regressions and block ablations to
measure how much of the raw gap remains once the other characteristics are accounted for.

The repository has two parts: **(A)** the pipeline that builds the database, and **(B)** the notebook that
produces the results.

```
README.md
.gitignore
.env.example
requirements.txt
scripts/                    (A) database pipeline: run_all.py, shared_settings.py and the step scripts
docs/                       (A) codebook.md (every column) and cleaning_notes.md (every cleaning step)
data/README.md              where the data live and how to get them (data files are not tracked)
data/reference/             small reference file: bigtech_institutions.csv (the Big Tech list)
notebooks/final_project.ipynb   (B) the analysis
```

## (A) Rebuilding the database

You do not need this part to reproduce the results: the notebook downloads the finished dataset (see (B)).

**Requirements.** Python 3 with `requests`, `pandas` and `pyarrow`. `requirements.txt` lists these and the
packages of the notebook:

```
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
```

**OpenAlex API key.** Without a key OpenAlex only gives a small daily budget shared by everyone on the same network.
Get a free key at https://openalex.org/settings/api, copy `.env.example` to `.env` at the project root and fill it in:

```
OPENALEX_API_KEY=your_key
```

`.env` is personal and git-ignored: never commit it.

**Run.**

```
python scripts/run_all.py
```

It runs the scripts below in order (each can also be run on its own). The download scripts save their pages as
they arrive and restart where they stopped, so an interrupted run (for example when the daily budget is used up)
can simply be started again.

| Script | What it does | Output |
|---|---|---|
| `bigtech_list.py` | documents the Big Tech list and why each firm is in or out | `data/reference/bigtech_institutions.csv` |
| `download_papers.py` | random sample of 10,000 CS papers per year from OpenAlex, fixed seed | `data/raw/works/` |
| `classify_funders.py` | classifies funders (company, government, nonprofit) | `data/raw/funder_types.csv` |
| `count_country_year.py` | counts by country and year on the whole OpenAlex database | `data/raw/country_year_counts.csv` |
| `download_macro.py` | OECD, IMF, World Bank, UNESCO and FRED indicators | `data/raw/macro_long.csv`, `macro_wide.csv` |
| `build_datasets.py` | builds the two datasets and the codebook | `data/processed/papers`, `country_year`, `codebook.md` |
| `clean_datasets.py` | fills macro gaps, flags missing reference lists, keeps English papers, removes works published twice | `data/processed/papers_clean`, `country_year_clean`, `cleaning_notes.md`, `macro_filled_log.csv`, `duplicates_removed.csv` |

`shared_settings.py` holds what all scripts share: folders, countries, years, the OpenAlex connection and the Big Tech list.

**Outputs.** The two files used for the analysis are `data/processed/papers_clean.parquet` (85,858 papers,
73 columns) and `data/processed/country_year_clean.parquet` (351 country-years). Column definitions are in
[docs/codebook.md](docs/codebook.md) and every cleaning step in [docs/cleaning_notes.md](docs/cleaning_notes.md).
The scripts write `codebook.md` and `cleaning_notes.md` into `data/processed/`; the copies in `docs/` are the ones
tracked in git, so copy them over if a rebuild changes them.

**Reference version.** OpenAlex is updated continuously (new papers, new citations, reclassified topics), so a new
run will not give exactly the same files. The files dated **5 December 2026** are the reference version used for
the results. `papers_clean.parquet` is published as a GitHub Release:

- release page: https://github.com/victoriavivass/openalex-project/releases/tag/data-2026-12-05
- direct download: https://github.com/victoriavivass/openalex-project/releases/download/data-2026-12-05/papers_clean.parquet

The notebook downloads the file from that direct URL, so **the tag `data-2026-12-05` must never be renamed or
deleted**. Size and SHA-256 of the reference files are in [data/README.md](data/README.md).

## (B) Reproducing the results

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/victoriavivass/openalex-project/blob/main/notebooks/final_project.ipynb)

Open `notebooks/final_project.ipynb` in Google Colab (badge above) and run all cells. The notebook does not need
the rest of the repository: its first code cell installs what Colab may be missing, and it downloads
`papers_clean.parquet` automatically from `DATA_URL` (set in the setup cell), the direct download URL of the
GitHub Release asset (tag `data-2026-12-05`, which must never be renamed or deleted). If a local copy exists at
`data/processed/papers_clean.parquet`, it is used instead, so the notebook also runs from a clone of the repository,
from the root or from `notebooks/`.

Two switches at the top of the setup cell: `FAST = True` runs on a stratified subsample of 15,000 papers for quick
checks, `FAST = False` on all papers (about 3 minutes on a 14-core laptop; estimated 10-15 minutes on Colab);
`RUN_EXTRAS = True` adds the optional analyses (heterogeneity by period and subfield, macro indicators).
Figures are saved to `figures/` and tables to `results/` (both git-ignored).
