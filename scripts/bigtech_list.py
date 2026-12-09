# Documents the Big Tech list: OpenAlex IDs, number of computer science papers, and why each firm is in or out.
#
# Our rule: a firm counts as Big Tech if it is a large technology company with its own research lab that
# publishes regularly in computer science, which we set at 300 papers or more (journal articles and conference
# papers) over 2014-2022, about 33 a year. The data show a clear gap around that value: the smallest firm kept
# (Salesforce) has about 360 papers and the largest one left out (Broadcom) about 160. Firms below the rule
# publish too little for their presence to be measured, and are mostly hardware or security businesses.
#
# Output: data/reference/bigtech_institutions.csv

import pandas as pd

from shared_settings import Bigtech_firms, Computer_science_filter, Reference_data_folder, get_openalex

# Candidates from our extended list that do not pass the rule, with their OpenAlex ID when there is one
Excluded_candidates = {
    "Broadcom": ("I4210127325", "Chip maker; fewer than 300 CS papers over 2014-2022"),
    "SK Hynix": ("I4405272917", "Memory chip maker; fewer than 300 CS papers over 2014-2022"),
    "ASML": ("I927257375", "Lithography equipment; fewer than 300 CS papers over 2014-2022"),
    "Dell": ("I4210149435", "Hardware vendor; fewer than 300 CS papers over 2014-2022"),
    "Palo Alto Networks": ("I4210108451", "Security vendor; fewer than 300 CS papers over 2014-2022"),
    "Anthropic": (None, "Founded in 2021; no CS paper in OpenAlex over 2014-2022"),
    "Palantir": (None, "No Palantir institution with CS output found in OpenAlex"),
}

# Why the firms added from the extended list were kept (the others are the usual Big Tech names)
Inclusion_reasons = {
    "Cisco": "Networking research lab; added from the extended candidate list",
    "Oracle": "Oracle Labs (databases, programming languages); added from the extended list",
    "SAP": "SAP research (enterprise software, data management); added from the extended list",
    "AMD": "Processor and GPU research; added from the extended list",
    "Salesforce": "Salesforce Research, active in AI and NLP; added from the extended list",
}


def count_cs_papers(institution_id):
    # Number of CS papers 2014-2022 with at least one author from this institution or its subsidiaries
    paper_filter = f"{Computer_science_filter},publication_year:2014-2022,authorships.institutions.lineage:{institution_id}"
    return get_openalex("/works", {"filter": paper_filter, "per_page": 1})["meta"]["count"]


Firm_rows = []

# Firms kept in the study
for firm, institution_ids in Bigtech_firms.items():
    for institution_id in institution_ids:
        institution = get_openalex(f"/institutions/{institution_id}")
        Firm_rows.append({"firm": firm, "institution_id": institution_id, "openalex_name": institution["display_name"], "country": institution.get("country_code"), "ror": institution.get("ror"), "cs_papers_2014_2022": count_cs_papers(institution_id), "included": 1, "reason": Inclusion_reasons.get(firm, "Core Big Tech firm with a large research lab")})

# Candidates left out, with their paper count when they exist in OpenAlex
for firm, (institution_id, reason) in Excluded_candidates.items():
    openalex_name = get_openalex(f"/institutions/{institution_id}")["display_name"] if institution_id else None
    paper_count = count_cs_papers(institution_id) if institution_id else 0
    Firm_rows.append({"firm": firm, "institution_id": institution_id, "openalex_name": openalex_name, "country": None, "ror": None, "cs_papers_2014_2022": paper_count, "included": 0, "reason": reason})

Bigtech_table = pd.DataFrame(Firm_rows)
Bigtech_table.to_csv(Reference_data_folder / "bigtech_institutions.csv", index=False)
print(Bigtech_table[["firm", "openalex_name", "cs_papers_2014_2022", "included"]].to_string(index=False))
print(f"\n{Bigtech_table.loc[Bigtech_table['included'] == 1, 'firm'].nunique()} firms kept, {(Bigtech_table['included'] == 0).sum()} candidates left out. Smallest firm kept: {Bigtech_table.loc[Bigtech_table['included'] == 1].groupby('firm')['cs_papers_2014_2022'].sum().min()} papers; largest left out: {Bigtech_table.loc[Bigtech_table['included'] == 0, 'cs_papers_2014_2022'].max()} papers")
