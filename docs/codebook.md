# Codebook

Built by `scripts/build_datasets.py`. All data come from free public sources, downloaded in December 2026.
The cleaned files (`papers_clean`, `country_year_clean`) have the same columns, with the changes listed in `cleaning_notes.md`.

## papers.csv / papers.parquet

89,998 computer science papers (journal articles and conference papers) published 2014-2022, drawn at random from OpenAlex (10,000 per year, fixed seed) among papers with an abstract and at least one author in an OECD country or China. Retracted papers are removed.

- Target: `target_top10` (16.0% of the sampled papers are in the top 10% of all computer science papers of the same year).
- Columns starting with `outcome_` are measured after publication and must never be used as predictors.
- Macro columns (`macro_...`) are the values for the paper's country in the year before publication.
- Industry involvement is measured through affiliations (`has_company_author`, `has_bigtech_author`). Funding variables are only informative when `has_funding_info` = 1.

| Column | Description | Missing |
|---|---|---|
| `work_id` | OpenAlex ID of the paper | 0% |
| `doi` | DOI | 6% |
| `title` | Title | 0% |
| `publication_year` | Year of publication (2014-2022) | 0% |
| `work_type` | article (journal) or conference-paper | 0% |
| `country_iso2` | Country of the paper (see country_rule) | 0% |
| `country_iso3` | Same, ISO3 code | 0% |
| `country_name` | Same, name | 0% |
| `country_rule` | How the country was chosen: corresponding author, else first author, else most common country among authors (OECD + China only) | 0% |
| `n_authors` | Number of authors | 0% |
| `n_institutions` | Number of distinct institutions | 0% |
| `n_countries` | Number of distinct countries | 0% |
| `international_collab` | 1 if authors come from more than one country | 0% |
| `n_unaffiliated_authors` | Authors with no institution recorded | 0% |
| `has_company_author` | 1 if at least one author is affiliated with a company (OpenAlex institution type) | 0% |
| `n_company_authors` | Number of company-affiliated authors | 0% |
| `share_company_authors` | Share of authors affiliated with a company | 0% |
| `first_author_company` | 1 if the first author is affiliated with a company | 0% |
| `last_author_company` | 1 if the last author is affiliated with a company | 0% |
| `has_bigtech_author` | 1 if at least one author is affiliated with a Big Tech firm or one of its subsidiaries (list in data/reference/bigtech_institutions.csv) | 0% |
| `n_bigtech_authors` | Number of Big Tech authors | 0% |
| `bigtech_firms` | Big Tech firms involved | 96% |
| `has_education_author` | 1 if at least one author is at a university | 0% |
| `has_government_author` | 1 if at least one author is at a government body | 0% |
| `has_facility_author` | 1 if at least one author is at a research facility (e.g. CNRS, Max Planck institutes) | 0% |
| `has_nonprofit_author` | 1 if at least one author is at a nonprofit | 0% |
| `has_healthcare_author` | 1 if at least one author is at a hospital or health institution | 0% |
| `university_only` | 1 if every recorded affiliation is a university | 0% |
| `academia_industry_collab` | 1 if the paper has both a university and a company author | 0% |
| `has_funding_info` | 1 if the publisher reported at least one funder. 0 means unknown, not unfunded | 0% |
| `n_funders` | Number of funders reported | 0% |
| `has_company_funder` | 1 if a reported funder is a company (type taken from ROR through OpenAlex) | 0% |
| `has_government_funder` | 1 if a reported funder is a government body | 0% |
| `has_nonprofit_funder` | 1 if a reported funder is a nonprofit (foundations...) | 0% |
| `has_bigtech_funder` | 1 if a reported funder is a Big Tech firm (matched on the funder's name) | 0% |
| `funder_names` | Names of the reported funders | 61% |
| `source_id` | OpenAlex ID of the journal or conference | 2% |
| `source_name` | Journal or conference name | 2% |
| `source_type` | journal, conference, repository... | 2% |
| `source_is_core` | Source is in the CWTS core list of scientific journals | 2% |
| `source_in_doaj` | Source is listed in the Directory of Open Access Journals | 2% |
| `is_oa` | Paper is open access | 0% |
| `oa_status` | Open access route (gold, green, hybrid, bronze, diamond, closed) | 0% |
| `language` | Language of the paper | 0% |
| `topic` | Main OpenAlex topic | 0% |
| `subfield` | Computer science subfield of the main topic | 0% |
| `n_topics` | Number of topics assigned | 0% |
| `keywords` | OpenAlex keywords | 0% |
| `n_keywords` | Number of keywords | 0% |
| `referenced_works_count` | Number of references | 0% |
| `title_n_words` | Words in the title | 0% |
| `abstract_n_words` | Words in the abstract | 0% |
| `abstract` | Abstract text | 0% |
| `target_top10` | TARGET: 1 if the paper is in the top 10% most cited of its field and year (OpenAlex normalised percentile) | 0% |
| `outcome_citation_percentile` | OUTCOME, do not use as a predictor: citation percentile within field and year | 0% |
| `outcome_cited_by_count` | OUTCOME, do not use as a predictor: number of citations at download date | 0% |
| `outcome_fwci` | OUTCOME, do not use as a predictor: field-weighted citation impact | 0% |
| `macro_berd_ict_services_pct` | Firm R&D in ICT services, % of firm R&D. Source: OECD MSTI. Value for the year before publication | 34% |
| `macro_berd_pct_gdp` | R&D performed by firms (BERD), % of GDP. Source: OECD MSTI. Value for the year before publication | 2% |
| `macro_education_spending_pct_gdp` | Public spending on education, % of GDP. Source: World Bank, gaps filled with UNESCO. Value for the year before publication | 40% |
| `macro_gbard_defence_pct` | Defence share of the government R&D budget, %. Source: OECD MSTI. Value for the year before publication | 31% |
| `macro_gbard_pct_gdp` | Government budget for R&D (GBARD), % of GDP. Source: OECD MSTI. Value for the year before publication | 30% |
| `macro_gbard_university_funds_pct` | Block funding to universities, % of civil government R&D budget. Source: OECD MSTI. Value for the year before publication | 35% |
| `macro_gdp_growth_pct` | Real GDP growth, %. Source: IMF. Value for the year before publication | 0% |
| `macro_gdp_per_capita_ppp` | GDP per capita, current international dollars (PPP). Source: IMF. Value for the year before publication | 0% |
| `macro_gerd_financed_business_pct` | Share of total R&D financed by firms, %. Source: OECD MSTI. Value for the year before publication | 7% |
| `macro_gerd_financed_gov_pct` | Share of total R&D financed by government, %. Source: OECD MSTI. Value for the year before publication | 7% |
| `macro_gerd_pct_gdp` | Total R&D spending (GERD), % of GDP. Source: OECD MSTI. Value for the year before publication | 2% |
| `macro_gov_balance_pct_gdp` | General government net lending (+) or borrowing (-), % of GDP. Source: IMF. Value for the year before publication | 0% |
| `macro_gov_debt_pct_gdp` | General government gross debt, % of GDP. Source: IMF. Value for the year before publication | 0% |
| `macro_gov_spending_pct_gdp` | General government expenditure, % of GDP. Source: IMF. Value for the year before publication | 0% |
| `macro_goverd_pct_gdp` | R&D performed by public labs (GOVERD), % of GDP. Source: OECD MSTI. Value for the year before publication | 1% |
| `macro_herd_financed_business_pct` | Share of university R&D financed by firms, %. Source: OECD MSTI. Value for the year before publication | 3% |
| `macro_herd_pct_gdp` | R&D performed by universities (HERD), % of GDP. Source: OECD MSTI. Value for the year before publication | 1% |
| `macro_long_term_interest_rate` | 10-year government bond yield, yearly average, %. Source: FRED, gaps filled with the OECD. Value for the year before publication | 5% |
| `macro_researchers_per_1000_employed` | Researchers per 1,000 employed. Source: OECD MSTI. Value for the year before publication | 7% |

## country_year.csv / country_year.parquet

351 rows: 39 countries (OECD + China) x 2014-2022. Counts are on the full OpenAlex population of computer science papers (no sampling, no abstract requirement). A paper counts in every country where one of its authors is based. Macro columns are for the year before (`year` - 1), as in the papers data.

| Column | Description | Missing |
|---|---|---|
| `country_iso2` | Country of the paper (see country_rule) | 0% |
| `country_iso3` | Same, ISO3 code | 0% |
| `country_name` | Same, name | 0% |
| `year` | Year | 0% |
| `n_bigtech` | Of which with at least one Big Tech author | 0% |
| `n_company` | Of which with at least one company author | 0% |
| `n_papers` | CS papers (journal articles and conference papers) with at least one author in the country (full OpenAlex population) | 0% |
| `n_with_funding_info` | Of which with funding information | 0% |
| `share_company` | n_company / n_papers, in % | 0% |
| `share_bigtech` | n_bigtech / n_papers, in % | 0% |
| `share_with_funding_info` | n_with_funding_info / n_papers, in % | 0% |
| `macro_berd_ict_services_pct` | Firm R&D in ICT services, % of firm R&D. Source: OECD MSTI. Value for the year before publication | 14% |
| `macro_berd_pct_gdp` | R&D performed by firms (BERD), % of GDP. Source: OECD MSTI. Value for the year before publication | 5% |
| `macro_education_spending_pct_gdp` | Public spending on education, % of GDP. Source: World Bank, gaps filled with UNESCO. Value for the year before publication | 10% |
| `macro_gbard_defence_pct` | Defence share of the government R&D budget, %. Source: OECD MSTI. Value for the year before publication | 11% |
| `macro_gbard_pct_gdp` | Government budget for R&D (GBARD), % of GDP. Source: OECD MSTI. Value for the year before publication | 7% |
| `macro_gbard_university_funds_pct` | Block funding to universities, % of civil government R&D budget. Source: OECD MSTI. Value for the year before publication | 11% |
| `macro_gdp_growth_pct` | Real GDP growth, %. Source: IMF. Value for the year before publication | 0% |
| `macro_gdp_per_capita_ppp` | GDP per capita, current international dollars (PPP). Source: IMF. Value for the year before publication | 0% |
| `macro_gerd_financed_business_pct` | Share of total R&D financed by firms, %. Source: OECD MSTI. Value for the year before publication | 14% |
| `macro_gerd_financed_gov_pct` | Share of total R&D financed by government, %. Source: OECD MSTI. Value for the year before publication | 15% |
| `macro_gerd_pct_gdp` | Total R&D spending (GERD), % of GDP. Source: OECD MSTI. Value for the year before publication | 6% |
| `macro_gov_balance_pct_gdp` | General government net lending (+) or borrowing (-), % of GDP. Source: IMF. Value for the year before publication | 0% |
| `macro_gov_debt_pct_gdp` | General government gross debt, % of GDP. Source: IMF. Value for the year before publication | 0% |
| `macro_gov_spending_pct_gdp` | General government expenditure, % of GDP. Source: IMF. Value for the year before publication | 3% |
| `macro_goverd_pct_gdp` | R&D performed by public labs (GOVERD), % of GDP. Source: OECD MSTI. Value for the year before publication | 4% |
| `macro_herd_financed_business_pct` | Share of university R&D financed by firms, %. Source: OECD MSTI. Value for the year before publication | 9% |
| `macro_herd_pct_gdp` | R&D performed by universities (HERD), % of GDP. Source: OECD MSTI. Value for the year before publication | 4% |
| `macro_long_term_interest_rate` | 10-year government bond yield, yearly average, %. Source: FRED, gaps filled with the OECD. Value for the year before publication | 5% |
| `macro_researchers_per_1000_employed` | Researchers per 1,000 employed. Source: OECD MSTI. Value for the year before publication | 15% |
