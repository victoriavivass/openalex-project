# Classifies the funders found in the downloaded papers as company, government, nonprofit, university...
#
# OpenAlex funders come without a type, but most of them have a ROR identifier (the international registry of
# research organisations). OpenAlex institutions use the same identifier and do have a type, so we look each
# funder up through its ROR ID. Funders without a ROR ID, or not found, get the type "unknown".
#
# Output: data/raw/funder_types.csv, one row per funder

import gzip
import json

import pandas as pd

from shared_settings import Raw_data_folder, get_openalex, short_id

# Collect every funder that appears in at least one downloaded paper
Funders_found = {}
for page_file in sorted((Raw_data_folder / "works").glob("*.json.gz")):
    for paper in json.load(gzip.open(page_file, "rt", encoding="utf-8")):
        for funder in paper.get("funders") or []:
            Funders_found[short_id(funder["id"])] = (funder["display_name"], short_id(funder.get("ror")))

Funder_table = pd.DataFrame([(funder_id, name, ror) for funder_id, (name, ror) in Funders_found.items()], columns=["funder_id", "funder_name", "ror"])
print("Distinct funders:", len(Funder_table), "| with a ROR ID:", Funder_table["ror"].notna().sum())

# Ask OpenAlex for the institution type behind each ROR ID, 50 IDs per request
Ror_ids = Funder_table["ror"].dropna().unique().tolist()
Type_by_ror = {}
for start in range(0, len(Ror_ids), 50):
    ror_batch = Ror_ids[start:start + 50]
    answer = get_openalex("/institutions", {"filter": "ror:" + "|".join(ror_batch), "per_page": 200, "select": "ror,type"})
    for institution in answer["results"]:
        Type_by_ror[short_id(institution["ror"])] = institution["type"]

Funder_table["funder_type"] = Funder_table["ror"].map(Type_by_ror).fillna("unknown")
Funder_table.to_csv(Raw_data_folder / "funder_types.csv", index=False)
print("\nNumber of funders by type:")
print(Funder_table["funder_type"].value_counts().to_string())

# A few names per type, to check that the classification makes sense
for funder_type in ["company", "government", "nonprofit", "unknown"]:
    examples = Funder_table.loc[Funder_table["funder_type"] == funder_type, "funder_name"].head(5).tolist()
    print(f"{funder_type}: {'; '.join(examples)}")
