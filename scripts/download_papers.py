# Downloads a random sample of computer science papers from OpenAlex.
#
# For each year from 2014 to 2022 we draw 10,000 papers at random among CS journal articles and conference papers
# that have an abstract and at least one author based in an OECD country or China. The seed is fixed, so the same
# draw comes out every time. Pages are saved as they arrive in data/raw/works/ and pages already on disk are
# skipped, so the script can be stopped and restarted without losing anything.

import gzip
import json

from shared_settings import Computer_science_filter, Country_filter, Publication_years, Raw_data_folder, get_openalex

Papers_per_year = 10_000  # the largest random sample OpenAlex allows in one go
Papers_per_page = 200
Random_seed = 2026

# Only the fields we use, to keep the downloads small
Fields_to_download = ["id", "doi", "title", "publication_year", "publication_date", "language", "type", "primary_location", "open_access", "authorships", "institutions_distinct_count", "countries_distinct_count", "corresponding_institution_ids", "primary_topic", "topics", "keywords", "funders", "referenced_works_count", "abstract_inverted_index", "is_retracted", "cited_by_count", "fwci", "citation_normalized_percentile"]

Pages_folder = Raw_data_folder / "works"
Pages_folder.mkdir(exist_ok=True)

for year in Publication_years:
    year_filter = f"{Computer_science_filter},publication_year:{year},has_abstract:true,{Country_filter}"
    for page in range(1, Papers_per_year // Papers_per_page + 1):
        page_file = Pages_folder / f"{year}_{page:02d}.json.gz"
        if page_file.exists():
            continue
        answer = get_openalex("/works", {"filter": year_filter, "sample": Papers_per_year, "seed": Random_seed, "per_page": Papers_per_page, "page": page, "select": ",".join(Fields_to_download)})
        # An empty page means the year has fewer papers than the sample size, so we move on
        if not answer["results"]:
            break
        with gzip.open(page_file, "wt", encoding="utf-8") as output:
            json.dump(answer["results"], output)
    print(year, "done:", len(list(Pages_folder.glob(f"{year}_*.json.gz"))), "pages")

All_pages = sorted(Pages_folder.glob("*.json.gz"))
print(f"\nDownloaded pages: {len(All_pages)} (about {len(All_pages) * Papers_per_page:,} papers), {sum(page_file.stat().st_size for page_file in All_pages) / 1e6:.0f} MB on disk")

# Peek at one downloaded paper to check what we got
First_paper = json.load(gzip.open(All_pages[0], "rt", encoding="utf-8"))[0]
print("Fields of a downloaded paper:", list(First_paper))
print("Example:", First_paper["title"], "|", First_paper["publication_year"], "|", First_paper["type"], "|", len(First_paper["authorships"]), "authors")
