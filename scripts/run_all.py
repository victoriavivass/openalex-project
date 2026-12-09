# Rebuilds the whole dataset from scratch by running the data scripts in the right order.
# Each script can also be run on its own; the order only matters because later scripts read what earlier ones saved.

import runpy
from pathlib import Path

Scripts_in_order = [
    "bigtech_list.py",  # documents the Big Tech firms and why each one is in or out
    "download_papers.py",  # random sample of CS papers from OpenAlex (restarts where it stopped)
    "classify_funders.py",  # needs the downloaded papers
    "count_country_year.py",  # counts on the whole OpenAlex database, for the country-year panel
    "download_macro.py",  # OECD, IMF, World Bank, UNESCO and FRED indicators
    "build_datasets.py",  # needs everything above
    "clean_datasets.py",  # needs the datasets built just before
]

Scripts_folder = Path(__file__).resolve().parent
for script in Scripts_in_order:
    print(f"\nRunning {script}")
    runpy.run_path(str(Scripts_folder / script), run_name="__main__")
