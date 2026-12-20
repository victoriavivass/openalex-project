# Data

Data files are **not tracked in git** (see `.gitignore`). Only this README and the small reference file in
`data/reference/` are.

| Folder | Content | Tracked |
|---|---|---|
| `data/raw/` | untouched downloads from OpenAlex and the macro sources (written by the scripts) | no |
| `data/processed/` | datasets built by the scripts, including `papers_clean.parquet` and `country_year_clean.parquet` | no |
| `data/reference/` | `bigtech_institutions.csv`: the Big Tech firms, their OpenAlex IDs and why each one is in or out | yes |

## How to get the data

`papers_clean.parquet` is published as a GitHub Release asset (public, no login needed):

- release page: https://github.com/victoriavivass/openalex-project/releases/tag/data-2026-12-05
- direct download: https://github.com/victoriavivass/openalex-project/releases/download/data-2026-12-05/papers_clean.parquet

**The tag `data-2026-12-05` must never be renamed or deleted**: the notebook downloads the data from this URL.

- **To reproduce the results**, nothing to do: `notebooks/final_project.ipynb` downloads `papers_clean.parquet`
  from the direct URL above (its `DATA_URL`) into `data/processed/papers_clean.parquet`, and uses that local copy if
  it already exists.
- **To use the files locally**, download `papers_clean.parquet` from the direct URL above and put it in
  `data/processed/`. `country_year_clean.parquet` is not in the release: get it from the group's Google Drive folder
  (same `data/processed` structure) or rebuild it.
- **To rebuild them** from the sources, run `python scripts/run_all.py` (see the main README). OpenAlex changes over
  time, so a rebuild will not match the reference version exactly.

## Reference version (5 December 2026)

Check a downloaded file against these values (`sha256sum file`, or `Get-FileHash file` in PowerShell):

| File | Size (bytes) | SHA-256 |
|---|---|---|
| `papers_clean.parquet` | 69,866,488 | `6f3d57ea554422bff7032623f3ffb26ea5ac365044ae9ea9d016732a278ba036` |
| `country_year_clean.parquet` | 74,945 | `9fa31c1c303a26dd6326d58d0179c365a30e9b6f45408558c11d8d3ba1427f68` |

`papers_clean.parquet`: 85,858 papers, 73 columns. `country_year_clean.parquet`: 351 rows (39 countries x 2014-2022).
Column definitions: [docs/codebook.md](../docs/codebook.md); cleaning steps: [docs/cleaning_notes.md](../docs/cleaning_notes.md).

The files were written with pyarrow 21: reading them needs `pyarrow>=21` (older versions fail with
"Repetition level histogram size mismatch").
