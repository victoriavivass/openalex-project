# Cleans the two datasets made by build_datasets.py and writes down every step in cleaning_notes.md.
#
# What it does:
#   macro data: fills the years some countries do not report, adds a proxy for government R&D funding,
#     and keeps only the indicators available for most papers, China included
#   papers: flags the papers whose reference list is missing (0 references)
#   papers: keeps English-language papers only, then drops the language column
#   papers: removes the second copy of works published twice (e.g. a conference paper and its journal version)
#
# Outputs, in data/processed/: papers_clean and country_year_clean (csv and parquet), macro_filled_log.csv
# (every macro value we filled, and how), duplicates_removed.csv and cleaning_notes.md (what was done and why)

import gzip
import json

import pandas as pd

from shared_settings import Processed_data_folder, Raw_data_folder, short_id

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

Papers = pd.read_parquet(Processed_data_folder / "papers.parquet")
Country_year = pd.read_parquet(Processed_data_folder / "country_year.parquet")
Cleaning_notes = []
print(f"Starting point: {len(Papers):,} papers x {Papers.shape[1]} columns, and {len(Country_year)} country-years x {Country_year.shape[1]} columns")

################################################################################
# Macro data

print("\nMacro data")
Macro_data = pd.read_csv(Raw_data_folder / "macro_wide.csv").sort_values(["iso3", "year"])

# China does not report its government R&D budget (GBARD), but it does report its total R&D spending and the
# share of it paid by government. Their product, the R&D financed by government as % of GDP, measures the same
# public effort from the spending side and exists for every country.
Macro_data["gov_financed_rd_pct_gdp"] = Macro_data["gerd_pct_gdp"] * Macro_data["gerd_financed_gov_pct"] / 100
print("New proxy gov_financed_rd_pct_gdp, a few values for 2018:")
print(Macro_data.loc[(Macro_data["year"] == 2018) & Macro_data["iso3"].isin(["CHN", "USA", "FRA", "DEU", "KOR"]), ["iso3", "gerd_pct_gdp", "gerd_financed_gov_pct", "gov_financed_rd_pct_gdp", "gbard_pct_gdp"]].round(2).to_string(index=False))

Indicators_kept = ["gov_debt_pct_gdp", "gov_balance_pct_gdp", "gov_spending_pct_gdp", "gdp_per_capita_ppp", "gdp_growth_pct", "long_term_interest_rate", "gerd_pct_gdp", "berd_pct_gdp", "herd_pct_gdp", "goverd_pct_gdp", "gov_financed_rd_pct_gdp", "gerd_financed_gov_pct", "gerd_financed_business_pct", "herd_financed_business_pct", "researchers_per_1000_employed"]
Indicators_dropped = {
    "gbard_pct_gdp": "not reported by China; replaced by gov_financed_rd_pct_gdp",
    "gbard_university_funds_pct": "not reported by China or South Korea",
    "gbard_defence_pct": "not reported by China or Israel",
    "berd_ict_services_pct": "not reported by China",
    "education_spending_pct_gdp": "not published for China by any source we found (World Bank, UNESCO)",
}
print(f"Keeping {len(Indicators_kept)} indicators, dropping {len(Indicators_dropped)}: {', '.join(Indicators_dropped)}")

# Many countries run their R&D surveys every 2 years (Switzerland every 4) and some series stop a year or two
# before 2022. Within each country, a gap between two reported years is filled by a straight line, and up to
# 2 years before the first or after the last reported year take the nearest value. Longer gaps stay empty.
Missing_before = Macro_data[Indicators_kept].isna().sum()
Filled_values = []
for indicator in Indicators_kept:
    for iso3, row_positions in Macro_data.groupby("iso3").groups.items():
        reported = Macro_data.loc[row_positions, indicator]
        interpolated = reported.interpolate(limit_area="inside")
        filled = interpolated.ffill(limit=2).bfill(limit=2)
        # Write down every value we created, with the way it was obtained
        for position in reported.index[reported.isna() & filled.notna()]:
            method = "interpolated" if pd.notna(interpolated[position]) else "carried from nearest year"
            Filled_values.append({"iso3": iso3, "year": Macro_data.at[position, "year"], "indicator": indicator, "value": filled[position], "method": method})
        Macro_data.loc[row_positions, indicator] = filled
Filled_values = pd.DataFrame(Filled_values)
Filled_values.to_csv(Processed_data_folder / "macro_filled_log.csv", index=False)

print(f"\nFilled {len(Filled_values)} missing macro values. Missing values per indicator (country-years), before and after:")
print(pd.DataFrame({"missing_before": Missing_before, "missing_after": Macro_data[Indicators_kept].isna().sum()}).to_string())
print("\nA few filled values (all of them are in macro_filled_log.csv):")
print(Filled_values.sample(8, random_state=1).round(2).to_string(index=False))

# Number of filled values in each country-year, so a model can check that the filling does not drive the results
Filled_per_country_year = Filled_values.groupby(["iso3", "year"]).size().rename("n_filled").reset_index()
Macro_data = Macro_data[["iso3", "year"] + Indicators_kept].merge(Filled_per_country_year, how="left", on=["iso3", "year"])
Macro_data["n_filled"] = Macro_data["n_filled"].fillna(0).astype(int)

# As in build_datasets.py, macro values are taken for the year before publication
Macro_data["year"] += 1
Macro_data = Macro_data.rename(columns={column: "macro_" + column for column in Indicators_kept + ["n_filled"]})


def replace_macro_columns(table, year_column):
    # Removes the old macro columns and attaches the cleaned ones, matching on country and year
    table = table.drop(columns=[column for column in table.columns if column.startswith("macro_")])
    merged = table.merge(Macro_data.rename(columns={"iso3": "country_iso3", "year": year_column}), how="left", on=["country_iso3", year_column])
    return merged


Papers = replace_macro_columns(Papers, "publication_year")
Country_year = replace_macro_columns(Country_year, "year")

Coverage = pd.DataFrame({"papers": Papers[["macro_" + indicator for indicator in Indicators_kept]].notna().mean(), "country_years": Country_year[["macro_" + indicator for indicator in Indicators_kept]].notna().mean()}).mul(100).round(1)
Coverage.index = Coverage.index.str.replace("macro_", "")
print("\nCoverage after cleaning (% of rows with a value):")
print(Coverage.to_string())

Coverage_lines = "\n".join(f"| `{indicator}` | {row.papers}% | {row.country_years}% |" for indicator, row in Coverage.iterrows())
Dropped_lines = "\n".join(f"- `{indicator}`: {reason}" for indicator, reason in Indicators_dropped.items())
Number_interpolated = int((Filled_values["method"] == "interpolated").sum())
Cleaning_notes.append(f"""## Macro data

**Backup sources.** Where the main source has no value, a second source measuring the same thing fills it (see `download_macro.py`): UNESCO for education spending (the World Bank takes these figures from UNESCO), and the OECD Key Economic Indicators for long-term interest rates (FRED hosts the same OECD series but not for every country). This added interest rates for China, Colombia, Costa Rica, Estonia, Latvia and Lithuania.

**Proxy for public R&D funding.** China does not report its government R&D budget (GBARD) to the OECD. We use instead `gov_financed_rd_pct_gdp` = total R&D spending (% of GDP) x share financed by government / 100, that is the R&D actually paid for by government, as % of GDP. It measures public R&D effort from the spending side rather than the budget side, and covers all countries.

**Filling reporting gaps.** Many countries run their R&D surveys every 2 years (Switzerland every 4), and some series stop a year or two before 2022. Within each country, a gap between two reported years is filled by linear interpolation, and up to 2 years before the first or after the last reported year take the nearest value. Longer gaps stay missing. {len(Filled_values)} values were filled ({Number_interpolated} interpolated, {len(Filled_values) - Number_interpolated} carried); each one is listed in `macro_filled_log.csv`, and `macro_n_filled` counts them for each row. Interpolation uses the next reported year, which is fine for a slowly moving control but worth keeping in mind.

**Indicators dropped** because they are missing for China (30% of the papers) or for whole countries, which would have left them below 80% coverage. They remain in `data/raw/macro_wide.csv` for a robustness check on the countries that report them:

{Dropped_lines}

**Coverage after cleaning** (% of non-missing values; macro values are for the year before publication):

| Indicator | Papers | Country-years |
|---|---|---|
{Coverage_lines}
""")

################################################################################
# Papers with no references

print("\nPapers with no references")
Number_without_references = int((Papers["referenced_works_count"] == 0).sum())
Share_without_references_by_type = Papers.groupby("work_type")["referenced_works_count"].apply(lambda counts: 100 * (counts == 0).mean()).round(1).to_dict()
Papers["references_missing"] = (Papers["referenced_works_count"] == 0).astype(int)
print(f"{Number_without_references:,} papers have 0 references and get references_missing = 1. Share by type (%): {Share_without_references_by_type}")
print("Number of references among the other papers:")
print(Papers.loc[Papers["references_missing"] == 0, "referenced_works_count"].describe().round(1).to_string())

Cleaning_notes.append(f"""## Papers with no references

{Number_without_references:,} papers ({100 * Number_without_references / len(Papers):.1f}%) have `referenced_works_count` = 0. A research paper without any reference is very rare, so a 0 almost always means the publisher did not deposit the reference list, not that the paper cites nothing (share of zeros: {Share_without_references_by_type['article']}% of journal articles, {Share_without_references_by_type['conference-paper']}% of conference papers). We add `references_missing` = 1 for these papers and keep the count as it is. With this flag a model can tell "unknown" apart from a genuinely short reference list, without us having to invent a value.
""")

################################################################################
# English-language papers only

print("\nEnglish-language papers only")
Number_before = len(Papers)
Languages = Papers["language"].fillna("missing").value_counts()
print("Languages before the filter:", Languages.head(8).to_dict())
Papers = Papers[Papers["language"] == "en"].drop(columns="language")
Number_dropped = Number_before - len(Papers)
Other_languages = Languages.drop("en")
Main_other_languages = ", ".join(f"{language} {count}" for language, count in Other_languages.head(6).items())
print(f"Dropped {Number_dropped:,} papers not in English, {len(Papers):,} left. The language column is removed.")

Cleaning_notes.append(f"""## English-language papers only

We keep the {len(Papers):,} papers written in English and drop {Number_dropped:,} ({100 * Number_dropped / Number_before:.1f}%): {Main_other_languages}, others {Other_languages.iloc[6:].sum()}. The text features (title, abstract, keywords) and OpenAlex's topic classification work best in English and are less reliable for other languages, and papers in other languages are cited less for reasons unrelated to their quality or authors, which would blur the top-10% target. Once only English papers remain, the `language` column carries no information, so we remove it.
""")

################################################################################
# Works published twice

print("\nWorks published twice")
# The same work sometimes appears twice, typically a conference paper later published in a journal under the same title.
# Two papers count as the same work when their titles match (ignoring case, spaces and punctuation) and they share at
# least one author. Papers with the same title but no author in common are different works with a generic title
# ("Editorial", "Demo hour"...), so they are kept.
Papers["title_key"] = Papers["title"].fillna("").str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
Same_title = Papers[(Papers["title_key"] != "") & Papers["title_key"].duplicated(keep=False)]
print(f"{len(Same_title)} papers share their title with at least one other paper ({Same_title['title_key'].nunique()} titles)")

# Author IDs are not part of the dataset, so we read them from the raw downloads, for these papers only
Candidate_ids = set(Same_title["work_id"])
Author_ids = {}
for page_file in sorted((Raw_data_folder / "works").glob("*.json.gz")):
    for paper in json.load(gzip.open(page_file, "rt", encoding="utf-8")):
        work_id = short_id(paper["id"])
        if work_id in Candidate_ids:
            Author_ids[work_id] = {short_id(authorship["author"]["id"]) for authorship in paper.get("authorships") or [] if (authorship.get("author") or {}).get("id")}


def find_copies(same_title_group):
    # Goes through the versions from the one we prefer to keep to the last, and marks as copies those that share an
    # author with a version already kept. We prefer the earliest version, and on the same year the journal article,
    # which is usually the complete version of the work.
    ordered = same_title_group.assign(journal_first=(same_title_group["work_type"] != "article").astype(int)).sort_values(["publication_year", "journal_first", "work_id"])
    kept_ids, copies = [], []
    for _, version in ordered.iterrows():
        version_authors = Author_ids.get(version["work_id"], set())
        kept_twin = next((kept_id for kept_id in kept_ids if version_authors & Author_ids.get(kept_id, set())), None)
        if kept_twin:
            copies.append({"work_id_removed": version["work_id"], "work_id_kept": kept_twin, "title": version["title"], "type_removed": version["work_type"], "year_removed": version["publication_year"]})
        else:
            kept_ids.append(version["work_id"])
    return copies


Copies_removed = pd.DataFrame([copy for _, group in Same_title.groupby("title_key") for copy in find_copies(group)])
Kept_versions = Papers.set_index("work_id").loc[Copies_removed["work_id_kept"], ["work_type", "publication_year"]].reset_index(drop=True)
Copies_removed["type_kept"], Copies_removed["year_kept"] = Kept_versions["work_type"].values, Kept_versions["publication_year"].values
Copies_removed.to_csv(Processed_data_folder / "duplicates_removed.csv", index=False)
Papers = Papers[~Papers["work_id"].isin(Copies_removed["work_id_removed"])].drop(columns="title_key")

Type_pairs = (Copies_removed["type_kept"] + " kept, " + Copies_removed["type_removed"] + " removed").value_counts().to_dict()
print(f"Removed {len(Copies_removed)} copies, {len(Papers):,} papers left. Kept vs removed version: {Type_pairs}")
print("A few examples (all of them are in duplicates_removed.csv):")
print(Copies_removed[["title", "type_kept", "year_kept", "type_removed", "year_removed"]].head(6).to_string(index=False, max_colwidth=60))

Cleaning_notes.append(f"""## Works published twice

{len(Same_title)} papers share their title with at least one other paper. We consider two papers to be the same work when their titles match (ignoring case, spaces and punctuation) and they have at least one author in common; papers with the same title but different authors are distinct works with a generic title and are kept. For each work published twice we keep the earliest version, and on the same year the journal article, which is usually the complete version. This removes {len(Copies_removed)} copies ({'; '.join(f'{pair}: {count}' for pair, count in Type_pairs.items())}). The list is in `duplicates_removed.csv`. Keeping both versions would count the same work twice, with almost the same features and often the same top-10% label.
""")

################################################################################
# Save

for file_name, table in [("papers_clean", Papers), ("country_year_clean", Country_year)]:
    table.to_csv(Processed_data_folder / f"{file_name}.csv", index=False)
    table.to_parquet(Processed_data_folder / f"{file_name}.parquet", index=False)

Notes_header = f"""# Cleaning notes

Produced by `scripts/clean_datasets.py` from `papers.parquet` and `country_year.parquet`. Result: `papers_clean` ({len(Papers):,} papers, {Papers.shape[1]} columns) and `country_year_clean` ({len(Country_year)} rows, {Country_year.shape[1]} columns). Column definitions are in `codebook.md`; the columns added here are `references_missing`, `macro_gov_financed_rd_pct_gdp` and `macro_n_filled`.

"""
(Processed_data_folder / "cleaning_notes.md").write_text(Notes_header + "\n".join(Cleaning_notes))

print("\nFinal datasets")
print(f"papers_clean: {len(Papers):,} papers x {Papers.shape[1]} columns | country_year_clean: {len(Country_year)} rows x {Country_year.shape[1]} columns")
print(f"Top 10%: {100 * Papers['target_top10'].mean():.1f}% | company author: {100 * Papers['has_company_author'].mean():.1f}% | Big Tech author: {100 * Papers['has_bigtech_author'].mean():.1f}%")
print("Papers per year:", Papers["publication_year"].value_counts().sort_index().to_dict())
print("Main numeric variables:")
print(Papers[["n_authors", "n_institutions", "n_countries", "referenced_works_count", "abstract_n_words", "macro_gov_debt_pct_gdp", "macro_gov_financed_rd_pct_gdp"]].describe().round(2).to_string())
