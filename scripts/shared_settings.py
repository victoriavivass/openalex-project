# Settings and small helpers shared by all the data scripts: folders, scope of the study,
# the OpenAlex connection and the list of Big Tech firms.

import os
import re
import time
from pathlib import Path

import requests

################################################################################
# Folders

Project_folder = Path(__file__).resolve().parents[1]
Raw_data_folder = Project_folder / "data" / "raw"
Processed_data_folder = Project_folder / "data" / "processed"
Reference_data_folder = Project_folder / "data" / "reference"
for Folder in (Raw_data_folder, Processed_data_folder, Reference_data_folder):
    Folder.mkdir(parents=True, exist_ok=True)

################################################################################
# Scope of the study

Publication_years = list(range(2014, 2023))
Macro_years = list(range(2012, 2023))  # one extra year so macro data can be taken the year before publication

# OpenAlex field 17 is Computer Science. Conference papers are a separate type in OpenAlex and that is where
# most CS research (and most Big Tech research) is published, so we keep them with journal articles.
# Preprints are left out: many are copies of a published paper and they are not peer reviewed.
Computer_science_filter = "primary_topic.field.id:17,type:article|conference-paper"

# The 38 OECD members plus China, from the two-letter code used by OpenAlex to the three-letter code used by the OECD and the IMF
Country_codes = {"AU": "AUS", "AT": "AUT", "BE": "BEL", "CA": "CAN", "CL": "CHL", "CO": "COL", "CR": "CRI", "CZ": "CZE", "DK": "DNK", "EE": "EST", "FI": "FIN", "FR": "FRA", "DE": "DEU", "GR": "GRC", "HU": "HUN", "IS": "ISL", "IE": "IRL", "IL": "ISR", "IT": "ITA", "JP": "JPN", "KR": "KOR", "LV": "LVA", "LT": "LTU", "LU": "LUX", "MX": "MEX", "NL": "NLD", "NZ": "NZL", "NO": "NOR", "PL": "POL", "PT": "PRT", "SK": "SVK", "SI": "SVN", "ES": "ESP", "SE": "SWE", "CH": "CHE", "TR": "TUR", "GB": "GBR", "US": "USA", "CN": "CHN"}
Country_filter = "authorships.institutions.country_code:" + "|".join(Country_codes)

################################################################################
# Connection to OpenAlex

# Without a key OpenAlex only gives a small daily budget shared by everyone on the same network.
# A free personal key raises it: it is read from a .env file at the project root (OPENALEX_API_KEY=...).
Env_file = Project_folder / ".env"
if Env_file.exists():
    for Line in Env_file.read_text().splitlines():
        if "=" in Line and not Line.strip().startswith("#"):
            Key_name, Key_value = Line.split("=", 1)
            os.environ.setdefault(Key_name.strip(), Key_value.strip().strip('"'))

Openalex_api_key = os.getenv("OPENALEX_API_KEY")
Openalex_url = "https://api.openalex.org"
Http_session = requests.Session()
Http_session.headers.update({"User-Agent": "ensae-appstat-project (academic use)"})


def get_openalex(path, params=None, max_tries=6):
    # Sends one request to OpenAlex and returns the answer as a dictionary
    params = dict(params or {})
    if Openalex_api_key:
        params["api_key"] = Openalex_api_key
    url = path if path.startswith("http") else Openalex_url + path
    waiting_time = 2
    for attempt in range(max_tries):
        try:
            answer = Http_session.get(url, params=params, timeout=120)
        except requests.RequestException:
            # Network hiccup: wait a bit longer each time and try again
            time.sleep(waiting_time)
            waiting_time *= 2
            continue
        if answer.status_code == 200:
            return answer.json()
        # When the daily budget is used up there is no point retrying today
        if answer.status_code == 429 and "budget" in answer.text.lower():
            raise RuntimeError("OpenAlex daily budget used up. Add an API key to .env or rerun tomorrow: the scripts restart where they stopped.\n" + answer.text[:300])
        # Too many requests at once, or a server error: wait and retry
        if answer.status_code == 429 or answer.status_code >= 500:
            time.sleep(float(answer.headers.get("Retry-After", waiting_time)))
            waiting_time *= 2
            continue
        # Anything else is usually a mistake in the request itself, so we show it
        raise RuntimeError(f"HTTP {answer.status_code} for {url}: {answer.text[:300]}")
    raise RuntimeError(f"No answer from OpenAlex after {max_tries} tries: {url}")


def short_id(openalex_url):
    # Turns 'https://openalex.org/I123' into 'I123'
    return openalex_url.rsplit("/", 1)[-1] if openalex_url else None


################################################################################
# Big Tech firms

# Each firm is identified by its top-level OpenAlex institution. An author counts as Big Tech when one of
# these IDs appears in the lineage of their institution, which also catches subsidiaries (Google DeepMind
# sits under Alphabet, Microsoft Research Asia under Microsoft...). How the list was chosen is explained
# in bigtech_list.py and data/reference/bigtech_institutions.csv.
Bigtech_firms = {"Alphabet (Google, DeepMind)": ["I4210128969"], "Microsoft": ["I1290206253"], "Meta (Facebook)": ["I4210114444"], "Amazon": ["I1311688040"], "Apple": ["I4210153776"], "IBM": ["I1341412227"], "Nvidia": ["I4210127875"], "Intel": ["I1343180700"], "Cisco": ["I135428043"], "Oracle": ["I1342911587"], "SAP": ["I4210132444"], "AMD": ["I4210137977"], "Salesforce": ["I4210155268"], "Samsung": ["I2250650973", "I4399598381"], "Huawei": ["I2250955327"], "Alibaba": ["I45928872"], "Tencent": ["I2250653659"], "Baidu": ["I98301712"], "ByteDance": ["I4405256866"]}
Bigtech_institution_to_firm = {institution_id: firm for firm, institution_ids in Bigtech_firms.items() for institution_id in institution_ids}

# Funders have no lineage in OpenAlex, so Big Tech funders are recognised by their name
Bigtech_funder_pattern = re.compile(r"\b(google|alphabet|deepmind|microsoft|meta platforms|facebook|amazon|apple inc|apple\b|ibm|nvidia|intel corporation|intel\b|cisco|oracle|sap se|sap ag|advanced micro devices|amd\b|salesforce|samsung|huawei|alibaba|tencent|baidu|bytedance)", re.IGNORECASE)
