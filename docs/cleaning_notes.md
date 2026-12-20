# Cleaning notes

Produced by `scripts/clean_datasets.py` from `papers.parquet` and `country_year.parquet`. Result: `papers_clean` (85,858 papers, 73 columns) and `country_year_clean` (351 rows, 27 columns). Column definitions are in `codebook.md`; the columns added here are `references_missing`, `macro_gov_financed_rd_pct_gdp` and `macro_n_filled`.

## Macro data

**Backup sources.** Where the main source has no value, a second source measuring the same thing fills it (see `download_macro.py`): UNESCO for education spending (the World Bank takes these figures from UNESCO), and the OECD Key Economic Indicators for long-term interest rates (FRED hosts the same OECD series but not for every country). This added interest rates for China, Colombia, Costa Rica, Estonia, Latvia and Lithuania.

**Proxy for public R&D funding.** China does not report its government R&D budget (GBARD) to the OECD. We use instead `gov_financed_rd_pct_gdp` = total R&D spending (% of GDP) x share financed by government / 100, that is the R&D actually paid for by government, as % of GDP. It measures public R&D effort from the spending side rather than the budget side, and covers all countries.

**Filling reporting gaps.** Many countries run their R&D surveys every 2 years (Switzerland every 4), and some series stop a year or two before 2022. Within each country, a gap between two reported years is filled by linear interpolation, and up to 2 years before the first or after the last reported year take the nearest value. Longer gaps stay missing. 316 values were filled (180 interpolated, 136 carried); each one is listed in `macro_filled_log.csv`, and `macro_n_filled` counts them for each row. Interpolation uses the next reported year, which is fine for a slowly moving control but worth keeping in mind.

**Indicators dropped** because they are missing for China (30% of the papers) or for whole countries, which would have left them below 80% coverage. They remain in `data/raw/macro_wide.csv` for a robustness check on the countries that report them:

- `gbard_pct_gdp`: not reported by China; replaced by gov_financed_rd_pct_gdp
- `gbard_university_funds_pct`: not reported by China or South Korea
- `gbard_defence_pct`: not reported by China or Israel
- `berd_ict_services_pct`: not reported by China
- `education_spending_pct_gdp`: not published for China by any source we found (World Bank, UNESCO)

**Coverage after cleaning** (% of non-missing values; macro values are for the year before publication):

| Indicator | Papers | Country-years |
|---|---|---|
| `gov_debt_pct_gdp` | 100.0% | 100.0% |
| `gov_balance_pct_gdp` | 100.0% | 100.0% |
| `gov_spending_pct_gdp` | 99.9% | 97.4% |
| `gdp_per_capita_ppp` | 100.0% | 100.0% |
| `gdp_growth_pct` | 100.0% | 100.0% |
| `long_term_interest_rate` | 98.3% | 95.7% |
| `gerd_pct_gdp` | 99.8% | 99.4% |
| `berd_pct_gdp` | 99.8% | 99.4% |
| `herd_pct_gdp` | 99.8% | 99.4% |
| `goverd_pct_gdp` | 99.8% | 99.4% |
| `gov_financed_rd_pct_gdp` | 97.6% | 96.9% |
| `gerd_financed_gov_pct` | 97.6% | 96.9% |
| `gerd_financed_business_pct` | 97.6% | 96.9% |
| `herd_financed_business_pct` | 99.8% | 99.4% |
| `researchers_per_1000_employed` | 95.5% | 91.2% |

## Papers with no references

7,420 papers (8.2%) have `referenced_works_count` = 0. A research paper without any reference is very rare, so a 0 almost always means the publisher did not deposit the reference list, not that the paper cites nothing (share of zeros: 12.2% of journal articles, 5.2% of conference papers). We add `references_missing` = 1 for these papers and keep the count as it is. With this flag a model can tell "unknown" apart from a genuinely short reference list, without us having to invent a value.

## English-language papers only

We keep the 85,962 papers written in English and drop 4,036 (4.5%): zh 1330, ko 650, es 630, fr 561, tr 216, ja 164, others 485. The text features (title, abstract, keywords) and OpenAlex's topic classification work best in English and are less reliable for other languages, and papers in other languages are cited less for reasons unrelated to their quality or authors, which would blur the top-10% target. Once only English papers remain, the `language` column carries no information, so we remove it.

## Works published twice

229 papers share their title with at least one other paper. We consider two papers to be the same work when their titles match (ignoring case, spaces and punctuation) and they have at least one author in common; papers with the same title but different authors are distinct works with a generic title and are kept. For each work published twice we keep the earliest version, and on the same year the journal article, which is usually the complete version. This removes 104 copies (article kept, article removed: 35; article kept, conference-paper removed: 35; conference-paper kept, conference-paper removed: 18; conference-paper kept, article removed: 16). The list is in `duplicates_removed.csv`. Keeping both versions would count the same work twice, with almost the same features and often the same top-10% label.
