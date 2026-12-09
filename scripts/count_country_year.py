# Counts computer science papers by country and year on the whole OpenAlex database, not just our sample.
#
# OpenAlex can group papers by the country of their authors' institutions, so for each year we ask for four counts:
# all CS papers, papers with at least one author working for a company, papers with at least one Big Tech author,
# and papers that report a funder. A paper counts in every country where one of its authors is based: a paper
# written by French and American authors counts once for France and once for the United States.
#
# Output: data/raw/country_year_counts.csv

import pandas as pd

from shared_settings import Bigtech_institution_to_firm, Computer_science_filter, Country_codes, Publication_years, Raw_data_folder, get_openalex, short_id

# Each count is the base filter plus one extra condition
Extra_conditions = {"n_papers": "", "n_company": ",authorships.institutions.type:company", "n_bigtech": ",authorships.institutions.lineage:" + "|".join(Bigtech_institution_to_firm), "n_with_funding_info": ",funders.id:!null"}

Count_rows = []
for year in Publication_years:
    for count_name, extra_condition in Extra_conditions.items():
        answer = get_openalex("/works", {"filter": f"{Computer_science_filter},publication_year:{year}{extra_condition}", "group_by": "authorships.institutions.country_code", "per_page": 200})
        # OpenAlex returns one group per country; we keep the OECD countries and China
        for group in answer["group_by"]:
            country = short_id(group["key"])
            if country in Country_codes:
                Count_rows.append({"iso2": country, "year": year, "variable": count_name, "count": group["count"]})
    print(year, "done")

Country_year_counts = pd.DataFrame(Count_rows).pivot_table(index=["iso2", "year"], columns="variable", values="count", fill_value=0).reset_index()
Country_year_counts.to_csv(Raw_data_folder / "country_year_counts.csv", index=False)
print(f"\n{len(Country_year_counts)} country-years. Totals by year (a paper counts once per country involved):")
print(Country_year_counts.groupby("year")[list(Extra_conditions)].sum().to_string())
print("\nCountries with the most CS papers in 2022:")
print(Country_year_counts[Country_year_counts["year"] == 2022].nlargest(8, "n_papers").to_string(index=False))
