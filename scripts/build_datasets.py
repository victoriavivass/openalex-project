# Builds the two datasets we share from the raw downloads, plus the codebook that describes them.
#
# Outputs, in data/processed/:
#   papers.csv / papers.parquet               one row per paper, for predicting the top 10% most cited
#   country_year.csv / country_year.parquet   one row per country and year, for the regression on macro conditions
#   codebook.md                               what every column means

import gzip
import json
from collections import Counter

import pandas as pd

from shared_settings import Bigtech_funder_pattern, Bigtech_institution_to_firm, Country_codes, Processed_data_folder, Raw_data_folder, short_id

Country_names = {"AU": "Australia", "AT": "Austria", "BE": "Belgium", "CA": "Canada", "CL": "Chile", "CO": "Colombia", "CR": "Costa Rica", "CZ": "Czechia", "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany", "GR": "Greece", "HU": "Hungary", "IS": "Iceland", "IE": "Ireland", "IL": "Israel", "IT": "Italy", "JP": "Japan", "KR": "South Korea", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg", "MX": "Mexico", "NL": "Netherlands", "NZ": "New Zealand", "NO": "Norway", "PL": "Poland", "PT": "Portugal", "SK": "Slovakia", "SI": "Slovenia", "ES": "Spain", "SE": "Sweden", "CH": "Switzerland", "TR": "Turkey", "GB": "United Kingdom", "US": "United States", "CN": "China"}

# Type of each funder (company, government...), found by classify_funders.py
Funder_type_by_id = pd.read_csv(Raw_data_folder / "funder_types.csv").set_index("funder_id")["funder_type"].to_dict()


def rebuild_abstract(inverted_index):
    # OpenAlex stores abstracts as {word: [positions]}, so we put each word back at its position
    if not inverted_index:
        return None
    word_at_position = {position: word for word, positions in inverted_index.items() for position in positions}
    return " ".join(word_at_position[position] for position in sorted(word_at_position))


def choose_paper_country(authorships):
    # The country of a paper is the one of its corresponding author, else of its first author, else the most
    # common country among all authors. Only OECD countries and China are considered.
    def author_countries(author):
        return [country for country in author.get("countries") or [] if country in Country_codes]

    corresponding_authors = [author for author in authorships if author.get("is_corresponding")]
    first_authors = [author for author in authorships if author.get("author_position") == "first"]
    for rule, authors in [("corresponding", corresponding_authors), ("first_author", first_authors)]:
        countries = [country for author in authors for country in author_countries(author)]
        if countries:
            return Counter(countries).most_common(1)[0][0], rule
    # Neither rule worked: fall back on the most common country among all the authors
    countries = [country for author in authorships for country in author_countries(author)]
    if countries:
        return Counter(countries).most_common(1)[0][0], "most_common"
    return None, None


def describe_paper(paper):
    # Turns one OpenAlex paper into one row of our dataset
    authorships = paper.get("authorships") or []

    # Look at each author's institutions: their types (company, education...) and whether one belongs to a Big Tech firm
    institution_types_by_author, is_company_author, is_bigtech_author, bigtech_firms_found = [], [], [], set()
    unaffiliated_authors = 0
    for author in authorships:
        institutions = author.get("institutions") or []
        if not institutions:
            unaffiliated_authors += 1
        author_types = {institution.get("type") for institution in institutions}
        institution_types_by_author.append(author_types)
        is_company_author.append("company" in author_types)
        # The lineage lists the institution and all its parents, so subsidiaries are found too
        author_firms = {Bigtech_institution_to_firm[short_id(parent)] for institution in institutions for parent in institution.get("lineage") or [] if short_id(parent) in Bigtech_institution_to_firm}
        is_bigtech_author.append(bool(author_firms))
        bigtech_firms_found |= author_firms
    all_institution_types = set().union(*institution_types_by_author) if institution_types_by_author else set()
    company_by_position = {author.get("author_position"): is_company for author, is_company in zip(authorships, is_company_author)}

    country, country_rule = choose_paper_country(authorships)
    source = (paper.get("primary_location") or {}).get("source") or {}
    primary_topic = paper.get("primary_topic") or {}
    funders = paper.get("funders") or []
    funder_types = [Funder_type_by_id.get(short_id(funder["id"]), "unknown") for funder in funders]
    citation_percentile = paper.get("citation_normalized_percentile") or {}
    abstract = rebuild_abstract(paper.get("abstract_inverted_index"))
    title = paper.get("title") or ""

    return {
        "work_id": short_id(paper["id"]), "doi": paper.get("doi"), "title": title, "publication_year": paper.get("publication_year"), "work_type": short_id(paper.get("type")), "country_iso2": country, "country_rule": country_rule,
        # Authors and affiliations
        "n_authors": len(authorships), "n_institutions": paper.get("institutions_distinct_count"), "n_countries": paper.get("countries_distinct_count"), "international_collab": int((paper.get("countries_distinct_count") or 0) > 1), "n_unaffiliated_authors": unaffiliated_authors,
        "has_company_author": int(any(is_company_author)), "n_company_authors": sum(is_company_author), "share_company_authors": sum(is_company_author) / len(authorships) if authorships else None, "first_author_company": int(bool(company_by_position.get("first"))), "last_author_company": int(bool(company_by_position.get("last"))),
        "has_bigtech_author": int(any(is_bigtech_author)), "n_bigtech_authors": sum(is_bigtech_author), "bigtech_firms": ";".join(sorted(bigtech_firms_found)) or None,
        "has_education_author": int("education" in all_institution_types), "has_government_author": int("government" in all_institution_types), "has_facility_author": int("facility" in all_institution_types), "has_nonprofit_author": int("nonprofit" in all_institution_types), "has_healthcare_author": int("healthcare" in all_institution_types),
        "university_only": int(bool(all_institution_types) and all_institution_types <= {"education"}), "academia_industry_collab": int("education" in all_institution_types and any(is_company_author)),
        # Funding, only known when the publisher reported it
        "has_funding_info": int(bool(funders)), "n_funders": len(funders), "has_company_funder": int("company" in funder_types), "has_government_funder": int("government" in funder_types), "has_nonprofit_funder": int("nonprofit" in funder_types), "has_bigtech_funder": int(any(Bigtech_funder_pattern.search(funder["display_name"] or "") for funder in funders)), "funder_names": ";".join(funder["display_name"] for funder in funders) or None,
        # Venue and open access
        "source_id": short_id(source.get("id")), "source_name": source.get("display_name"), "source_type": source.get("type"), "source_is_core": source.get("is_core"), "source_in_doaj": source.get("is_in_doaj"), "is_oa": (paper.get("open_access") or {}).get("is_oa"), "oa_status": (paper.get("open_access") or {}).get("oa_status"), "language": paper.get("language"),
        # Content
        "topic": primary_topic.get("display_name"), "subfield": (primary_topic.get("subfield") or {}).get("display_name"), "n_topics": len(paper.get("topics") or []), "keywords": ";".join(keyword["display_name"] for keyword in paper.get("keywords") or []) or None, "n_keywords": len(paper.get("keywords") or []),
        "referenced_works_count": paper.get("referenced_works_count"), "title_n_words": len(title.split()), "abstract_n_words": len(abstract.split()) if abstract else 0, "abstract": abstract, "is_retracted": paper.get("is_retracted"),
        # Outcomes, measured after publication: never use them as predictors
        "target_top10": citation_percentile.get("is_in_top_10_percent"), "outcome_citation_percentile": citation_percentile.get("value"), "outcome_cited_by_count": paper.get("cited_by_count"), "outcome_fwci": paper.get("fwci"),
    }


################################################################################
# Papers

Downloaded_papers = []
for page_file in sorted((Raw_data_folder / "works").glob("*.json.gz")):
    Downloaded_papers += json.load(gzip.open(page_file, "rt", encoding="utf-8"))

Papers = pd.DataFrame([describe_paper(paper) for paper in Downloaded_papers]).drop_duplicates("work_id")
Number_downloaded = len(Papers)
# Retracted papers are removed, and so are papers we could not attach to an OECD country or China
Papers = Papers[~Papers["is_retracted"].fillna(False) & Papers["country_iso2"].notna()].drop(columns="is_retracted")
Papers["target_top10"] = Papers["target_top10"].astype("boolean").astype("Int64")
Papers.insert(6, "country_iso3", Papers["country_iso2"].map(Country_codes))
Papers.insert(7, "country_name", Papers["country_iso2"].map(Country_names))
print(f"Papers: {Number_downloaded:,} downloaded, {len(Papers):,} kept after removing retracted papers and papers without an OECD or Chinese author")

# A first look at what we built
pd.set_option("display.width", 200)
print("\nType of paper:", Papers["work_type"].value_counts().to_dict())
print("How the country was chosen:", Papers["country_rule"].value_counts().to_dict())
print("Main countries:", Papers["country_iso2"].value_counts().head(10).to_dict())
print("\nShare of papers (%) with each kind of author or funder:")
print((100 * Papers[["has_company_author", "has_bigtech_author", "academia_industry_collab", "university_only", "international_collab", "has_funding_info", "has_company_funder", "has_bigtech_funder"]].mean()).round(1).to_string())
print("\nPapers by Big Tech firm:", Papers["bigtech_firms"].str.split(";").explode().value_counts().to_dict())
print("\nShare in the top 10% (%) with and without a Big Tech author:", (100 * Papers.groupby("has_bigtech_author")["target_top10"].mean()).round(1).to_dict())
print("\nNumeric variables:")
print(Papers[["n_authors", "n_institutions", "n_countries", "n_company_authors", "n_funders", "referenced_works_count", "title_n_words", "abstract_n_words"]].describe().round(1).to_string())
print("\nExample rows:")
print(Papers[["work_id", "publication_year", "work_type", "country_iso2", "n_authors", "has_company_author", "has_bigtech_author", "bigtech_firms", "subfield", "target_top10"]].sample(5, random_state=1).to_string(index=False))

# Macro data are taken for the year before publication: shifting their year by one does exactly that
Macro_data = pd.read_csv(Raw_data_folder / "macro_wide.csv")
Macro_data["year"] += 1
Macro_data = Macro_data.rename(columns={column: "macro_" + column for column in Macro_data.columns if column not in ("iso3", "year")})
Papers = Papers.merge(Macro_data, how="left", left_on=["country_iso3", "publication_year"], right_on=["iso3", "year"]).drop(columns=["iso3", "year"])
print("\nMacro data attached to the papers, share of papers with a value (%):")
print((100 * Papers.filter(like="macro_").notna().mean()).round(1).sort_values().to_string())

################################################################################
# Country-year panel

Country_year = pd.read_csv(Raw_data_folder / "country_year_counts.csv")
for count_name in ["n_company", "n_bigtech", "n_with_funding_info"]:
    Country_year["share_" + count_name[2:]] = 100 * Country_year[count_name] / Country_year["n_papers"]
Country_year.insert(1, "country_iso3", Country_year["iso2"].map(Country_codes))
Country_year.insert(2, "country_name", Country_year["iso2"].map(Country_names))
Country_year = Country_year.rename(columns={"iso2": "country_iso2"})
Country_year = Country_year.merge(Macro_data, how="left", left_on=["country_iso3", "year"], right_on=["iso3", "year"]).drop(columns="iso3").sort_values(["country_iso2", "year"])
print(f"\nCountry-year panel: {len(Country_year)} rows ({Country_year['country_iso2'].nunique()} countries x {Country_year['year'].nunique()} years)")
print("Share of papers with a Big Tech author (%), first and last year, for the countries with most papers:")
Biggest_countries = Country_year.groupby("country_iso2")["n_papers"].sum().nlargest(8).index
print(Country_year[Country_year["country_iso2"].isin(Biggest_countries) & Country_year["year"].isin([2014, 2022])].pivot(index="country_name", columns="year", values="share_bigtech").round(1).to_string())

for file_name, table in [("papers", Papers), ("country_year", Country_year)]:
    table.to_csv(Processed_data_folder / f"{file_name}.csv", index=False)
    table.to_parquet(Processed_data_folder / f"{file_name}.parquet", index=False)

################################################################################
# Codebook

Column_descriptions = {
    "work_id": "OpenAlex ID of the paper", "doi": "DOI", "title": "Title",
    "publication_year": "Year of publication (2014-2022)",
    "work_type": "article (journal) or conference-paper",
    "country_iso2": "Country of the paper (see country_rule)", "country_iso3": "Same, ISO3 code", "country_name": "Same, name",
    "country_rule": "How the country was chosen: corresponding author, else first author, else most common country among authors (OECD + China only)",
    "n_authors": "Number of authors", "n_institutions": "Number of distinct institutions", "n_countries": "Number of distinct countries",
    "international_collab": "1 if authors come from more than one country",
    "n_unaffiliated_authors": "Authors with no institution recorded",
    "has_company_author": "1 if at least one author is affiliated with a company (OpenAlex institution type)",
    "n_company_authors": "Number of company-affiliated authors",
    "share_company_authors": "Share of authors affiliated with a company",
    "first_author_company": "1 if the first author is affiliated with a company",
    "last_author_company": "1 if the last author is affiliated with a company",
    "has_bigtech_author": "1 if at least one author is affiliated with a Big Tech firm or one of its subsidiaries (list in data/reference/bigtech_institutions.csv)",
    "n_bigtech_authors": "Number of Big Tech authors", "bigtech_firms": "Big Tech firms involved",
    "has_education_author": "1 if at least one author is at a university",
    "has_government_author": "1 if at least one author is at a government body",
    "has_facility_author": "1 if at least one author is at a research facility (e.g. CNRS, Max Planck institutes)",
    "has_nonprofit_author": "1 if at least one author is at a nonprofit",
    "has_healthcare_author": "1 if at least one author is at a hospital or health institution",
    "university_only": "1 if every recorded affiliation is a university",
    "academia_industry_collab": "1 if the paper has both a university and a company author",
    "has_funding_info": "1 if the publisher reported at least one funder. 0 means unknown, not unfunded",
    "n_funders": "Number of funders reported",
    "has_company_funder": "1 if a reported funder is a company (type taken from ROR through OpenAlex)",
    "has_government_funder": "1 if a reported funder is a government body",
    "has_nonprofit_funder": "1 if a reported funder is a nonprofit (foundations...)",
    "has_bigtech_funder": "1 if a reported funder is a Big Tech firm (matched on the funder's name)",
    "funder_names": "Names of the reported funders",
    "source_id": "OpenAlex ID of the journal or conference", "source_name": "Journal or conference name",
    "source_type": "journal, conference, repository...", "source_is_core": "Source is in the CWTS core list of scientific journals",
    "source_in_doaj": "Source is listed in the Directory of Open Access Journals",
    "is_oa": "Paper is open access", "oa_status": "Open access route (gold, green, hybrid, bronze, diamond, closed)",
    "language": "Language of the paper",
    "topic": "Main OpenAlex topic", "subfield": "Computer science subfield of the main topic",
    "n_topics": "Number of topics assigned", "keywords": "OpenAlex keywords", "n_keywords": "Number of keywords",
    "referenced_works_count": "Number of references", "title_n_words": "Words in the title",
    "abstract_n_words": "Words in the abstract", "abstract": "Abstract text",
    "target_top10": "TARGET: 1 if the paper is in the top 10% most cited of its field and year (OpenAlex normalised percentile)",
    "outcome_citation_percentile": "OUTCOME, do not use as a predictor: citation percentile within field and year",
    "outcome_cited_by_count": "OUTCOME, do not use as a predictor: number of citations at download date",
    "outcome_fwci": "OUTCOME, do not use as a predictor: field-weighted citation impact",
    "year": "Year", "n_papers": "CS papers (journal articles and conference papers) with at least one author in the country (full OpenAlex population)",
    "n_company": "Of which with at least one company author", "n_bigtech": "Of which with at least one Big Tech author",
    "n_with_funding_info": "Of which with funding information",
    "share_company": "n_company / n_papers, in %", "share_bigtech": "n_bigtech / n_papers, in %",
    "share_with_funding_info": "n_with_funding_info / n_papers, in %",
}
# Macro indicators: what they measure and where they come from
Macro_descriptions = {
    "gov_debt_pct_gdp": ("General government gross debt, % of GDP", "IMF"),
    "gov_balance_pct_gdp": ("General government net lending (+) or borrowing (-), % of GDP", "IMF"),
    "gov_spending_pct_gdp": ("General government expenditure, % of GDP", "IMF"),
    "gdp_per_capita_ppp": ("GDP per capita, current international dollars (PPP)", "IMF"),
    "gdp_growth_pct": ("Real GDP growth, %", "IMF"),
    "gerd_pct_gdp": ("Total R&D spending (GERD), % of GDP", "OECD MSTI"),
    "berd_pct_gdp": ("R&D performed by firms (BERD), % of GDP", "OECD MSTI"),
    "herd_pct_gdp": ("R&D performed by universities (HERD), % of GDP", "OECD MSTI"),
    "goverd_pct_gdp": ("R&D performed by public labs (GOVERD), % of GDP", "OECD MSTI"),
    "gbard_pct_gdp": ("Government budget for R&D (GBARD), % of GDP", "OECD MSTI"),
    "gerd_financed_gov_pct": ("Share of total R&D financed by government, %", "OECD MSTI"),
    "gerd_financed_business_pct": ("Share of total R&D financed by firms, %", "OECD MSTI"),
    "herd_financed_business_pct": ("Share of university R&D financed by firms, %", "OECD MSTI"),
    "gbard_university_funds_pct": ("Block funding to universities, % of civil government R&D budget", "OECD MSTI"),
    "gbard_defence_pct": ("Defence share of the government R&D budget, %", "OECD MSTI"),
    "berd_ict_services_pct": ("Firm R&D in ICT services, % of firm R&D", "OECD MSTI"),
    "researchers_per_1000_employed": ("Researchers per 1,000 employed", "OECD MSTI"),
    "education_spending_pct_gdp": ("Public spending on education, % of GDP", "World Bank, gaps filled with UNESCO"),
    "long_term_interest_rate": ("10-year government bond yield, yearly average, %", "FRED, gaps filled with the OECD"),
    "gov_financed_rd_pct_gdp": ("R&D financed by government, % of GDP (total R&D x government share). Proxy for the government R&D budget, which China does not report", "OECD MSTI"),
    "n_filled": ("Number of macro values in this row that were filled by interpolation (see cleaning_notes.md)", "computed"),
}
for indicator_name, (description, source) in Macro_descriptions.items():
    Column_descriptions["macro_" + indicator_name] = f"{description}. Source: {source}. Value for the year before publication"
Column_descriptions["references_missing"] = "1 if referenced_works_count is 0, which almost always means the reference list is missing (see cleaning_notes.md)"


def describe_columns(table):
    # One line per column: name, description and share of missing values
    lines = ["| Column | Description | Missing |", "|---|---|---|"]
    for column in table.columns:
        lines.append(f"| `{column}` | {Column_descriptions.get(column, '')} | {100 * table[column].isna().mean():.0f}% |")
    return "\n".join(lines)


Top10_share = Papers["target_top10"].mean() * 100
Codebook_text = f"""# Codebook

Built by `scripts/build_datasets.py`. All data come from free public sources, downloaded in December 2026.
The cleaned files (`papers_clean`, `country_year_clean`) have the same columns, with the changes listed in `cleaning_notes.md`.

## papers.csv / papers.parquet

{len(Papers):,} computer science papers (journal articles and conference papers) published 2014-2022, drawn at random from OpenAlex (10,000 per year, fixed seed) among papers with an abstract and at least one author in an OECD country or China. Retracted papers are removed.

- Target: `target_top10` ({Top10_share:.1f}% of the sampled papers are in the top 10% of all computer science papers of the same year).
- Columns starting with `outcome_` are measured after publication and must never be used as predictors.
- Macro columns (`macro_...`) are the values for the paper's country in the year before publication.
- Industry involvement is measured through affiliations (`has_company_author`, `has_bigtech_author`). Funding variables are only informative when `has_funding_info` = 1.

{describe_columns(Papers)}

## country_year.csv / country_year.parquet

{len(Country_year)} rows: {Country_year['country_iso2'].nunique()} countries (OECD + China) x 2014-2022. Counts are on the full OpenAlex population of computer science papers (no sampling, no abstract requirement). A paper counts in every country where one of its authors is based. Macro columns are for the year before (`year` - 1), as in the papers data.

{describe_columns(Country_year)}
"""
(Processed_data_folder / "codebook.md").write_text(Codebook_text)
print(f"Saved papers ({Papers.shape}) and country_year ({Country_year.shape}) to {Processed_data_folder}")
print(f"Top 10%: {Top10_share:.1f}% | company author: {100 * Papers['has_company_author'].mean():.1f}% | Big Tech author: {100 * Papers['has_bigtech_author'].mean():.1f}% | funding info: {100 * Papers['has_funding_info'].mean():.1f}%")
