# Downloads the country-level macro and R&D indicators for 2012-2022. All sources are free and need no key:
#   OECD MSTI (Main Science and Technology Indicators): R&D spending and who pays for it
#   IMF (World Economic Outlook and Public Finances in Modern History): public debt, deficit, spending, GDP
#   World Bank, with UNESCO to fill its gaps: public spending on education
#   FRED (St. Louis Fed), with the OECD Key Economic Indicators to fill its gaps: 10-year government bond yields
#
# When two sources give the same indicator, the main one is used and the backup only fills its gaps. Both pairs
# measure the same thing (the World Bank takes its education figures from UNESCO, and FRED hosts the OECD
# interest rate series), so mixing them is safe.
#
# Outputs: data/raw/macro_long.csv (one row per country, year and indicator) and data/raw/macro_wide.csv (one row per country and year)

import io

import pandas as pd
import requests

from shared_settings import Country_codes, Macro_years, Raw_data_folder

Iso3_codes = list(Country_codes.values())
First_year, Last_year = Macro_years[0], Macro_years[-1]
Indicator_tables = []


def keep_indicator(table, source, priority=1):
    # Keeps our countries and years, drops empty values, and stores the table with its source.
    # Priority 1 is the main source for an indicator, priority 2 a backup that only fills gaps.
    table = table[table["iso3"].isin(Iso3_codes) & table["year"].between(First_year, Last_year)].dropna(subset=["value"])
    table = table.assign(source=source, priority=priority)
    Indicator_tables.append(table[["iso3", "year", "indicator", "value", "source", "priority"]])


################################################################################
# OECD MSTI

# We keep ratios, which compare across countries without any currency conversion
Msti_url = f"https://sdmx.oecd.org/public/rest/data/OECD.STI.STP,DSD_MSTI@DF_MSTI,/all?startPeriod={First_year}&endPeriod={Last_year}&format=csvfilewithlabels"
Msti_data = pd.read_csv(io.StringIO(requests.get(Msti_url, timeout=300).text), low_memory=False)
Msti_data = Msti_data.rename(columns={"REF_AREA": "iso3", "TIME_PERIOD": "year", "OBS_VALUE": "value"})

# OECD code of the measure and of its unit, and the name we give it
Msti_indicators = {
    ("G", "PT_B1GQ"): "gerd_pct_gdp",  # total R&D spending, % of GDP
    ("B", "PT_B1GQ"): "berd_pct_gdp",  # R&D done by firms, % of GDP
    ("H", "PT_B1GQ"): "herd_pct_gdp",  # R&D done by universities, % of GDP
    ("GV", "PT_B1GQ"): "goverd_pct_gdp",  # R&D done by public labs, % of GDP
    ("G_FG", "PT_GERD"): "gerd_financed_gov_pct",  # share of total R&D paid by government
    ("G_FB", "PT_GERD"): "gerd_financed_business_pct",  # share of total R&D paid by firms
    ("H_FB", "PT_HERD"): "herd_financed_business_pct",  # share of university R&D paid by firms
    ("C_GUF", "PT_GBARD_C"): "gbard_university_funds_pct",  # block funding to universities, % of the civil R&D budget
    ("C_DF", "PT_GBARD"): "gbard_defence_pct",  # defence share of the government R&D budget
    ("B_ICTS", "PT_BERD"): "berd_ict_services_pct",  # firm R&D in ICT services, % of firm R&D
    ("T_RS", "10P3EMP"): "researchers_per_1000_employed",
}
for (measure, unit), indicator_name in Msti_indicators.items():
    indicator_rows = Msti_data[(Msti_data["MEASURE"] == measure) & (Msti_data["UNIT_MEASURE"] == unit)]
    keep_indicator(indicator_rows.assign(indicator=indicator_name), "OECD MSTI")

# The government R&D budget (GBARD) has no ratio in MSTI, so we divide it by GDP, both in PPP dollars at current prices
Budget_and_gdp = Msti_data[(Msti_data["UNIT_MEASURE"] == "USD_PPP") & Msti_data["MEASURE"].isin(["C", "GDP"]) & (Msti_data["PRICE_BASE"] == "V")]
Budget_and_gdp = Budget_and_gdp.pivot_table(index=["iso3", "year"], columns="MEASURE", values="value").reset_index()
Budget_and_gdp["value"] = 100 * Budget_and_gdp["C"] / Budget_and_gdp["GDP"]
keep_indicator(Budget_and_gdp.assign(indicator="gbard_pct_gdp"), "OECD MSTI")

################################################################################
# IMF

Imf_indicators = {"GGXWDG_NGDP": "gov_debt_pct_gdp", "GGXCNL_NGDP": "gov_balance_pct_gdp", "exp": "gov_spending_pct_gdp", "PPPPC": "gdp_per_capita_ppp", "NGDP_RPCH": "gdp_growth_pct"}
for imf_code, indicator_name in Imf_indicators.items():
    # The IMF DataMapper returns every country at once, as {country: {year: value}}
    imf_answer = requests.get(f"https://www.imf.org/external/datamapper/api/v1/{imf_code}", timeout=120).json()
    imf_rows = [(iso3, int(year), value) for iso3, series in imf_answer["values"][imf_code].items() for year, value in series.items()]
    keep_indicator(pd.DataFrame(imf_rows, columns=["iso3", "year", "value"]).assign(indicator=indicator_name), "IMF")

################################################################################
# Education spending: World Bank first, UNESCO for the gaps

World_bank_url = f"https://api.worldbank.org/v2/country/{';'.join(Iso3_codes)}/indicator/SE.XPD.TOTL.GD.ZS?date={First_year}:{Last_year}&format=json&per_page=5000"
World_bank_rows = [(row["countryiso3code"], int(row["date"]), row["value"]) for row in requests.get(World_bank_url, timeout=120).json()[1]]
keep_indicator(pd.DataFrame(World_bank_rows, columns=["iso3", "year", "value"]).assign(indicator="education_spending_pct_gdp"), "World Bank")

for iso3 in Iso3_codes:
    unesco_url = f"https://api.uis.unesco.org/api/public/data/indicators?indicator=XGDP.FSGOV&geoUnit={iso3}&start={First_year}&end={Last_year}"
    unesco_records = requests.get(unesco_url, timeout=120).json().get("records", [])
    if unesco_records:
        unesco_table = pd.DataFrame(unesco_records).rename(columns={"geoUnit": "iso3"})
        keep_indicator(unesco_table.assign(indicator="education_spending_pct_gdp"), "UNESCO UIS", priority=2)

################################################################################
# Long-term interest rates: FRED first, OECD Key Economic Indicators for the gaps

for iso2, iso3 in Country_codes.items():
    fred_answer = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=IRLTLT01{iso2}M156N", timeout=60)
    # FRED has no series for some countries (China, for instance): we skip them here and the OECD fills them below
    if fred_answer.status_code != 200 or "observation_date" not in fred_answer.text[:200]:
        continue
    fred_table = pd.read_csv(io.StringIO(fred_answer.text))
    fred_table.columns = ["date", "value"]
    fred_table["value"] = pd.to_numeric(fred_table["value"], errors="coerce")
    fred_table["year"] = pd.to_datetime(fred_table["date"]).dt.year
    # Monthly yields, averaged over the year
    fred_table = fred_table.groupby("year", as_index=False)["value"].mean()
    keep_indicator(fred_table.assign(iso3=iso3, indicator="long_term_interest_rate"), "FRED")

Oecd_rates_url = f"https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_KEI@DF_KEI,/.A.IRLT.PA._Z._Z._Z?startPeriod={First_year}&endPeriod={Last_year}&format=csvfilewithlabels"
Oecd_rates = pd.read_csv(io.StringIO(requests.get(Oecd_rates_url, timeout=300).text))
Oecd_rates = Oecd_rates.rename(columns={"REF_AREA": "iso3", "TIME_PERIOD": "year", "OBS_VALUE": "value"})
keep_indicator(Oecd_rates.assign(indicator="long_term_interest_rate"), "OECD KEI", priority=2)

################################################################################
# Put everything together

Macro_long = pd.concat(Indicator_tables, ignore_index=True)
Macro_long["year"] = Macro_long["year"].astype(int)
# One value per country, year and indicator: the main source when it has one, the backup otherwise
Macro_long = Macro_long.sort_values("priority").drop_duplicates(["iso3", "year", "indicator"]).drop(columns="priority").sort_values(["indicator", "iso3", "year"])
Macro_long.to_csv(Raw_data_folder / "macro_long.csv", index=False)

Macro_wide = Macro_long.pivot_table(index=["iso3", "year"], columns="indicator", values="value").reset_index()
Macro_wide.to_csv(Raw_data_folder / "macro_wide.csv", index=False)

print(f"{len(Macro_long):,} values for {Macro_long['indicator'].nunique()} indicators. Number of values by source:")
print(Macro_long.groupby(["indicator", "source"]).size().to_string())
print("\nExample: France in 2018")
print(Macro_wide[(Macro_wide["iso3"] == "FRA") & (Macro_wide["year"] == 2018)].drop(columns=["iso3", "year"]).squeeze().round(2).to_string())

# Quick coverage check: share of the 39 countries x 11 years that have a value
print("\nShare of country-years with a value (%):")
Coverage = (Macro_wide.drop(columns=["iso3", "year"]).notna().sum() / (len(Iso3_codes) * len(Macro_years)) * 100).round(0)
print(Coverage.sort_values().to_string())
print("China has:", [column for column in Macro_wide.columns if Macro_wide.loc[Macro_wide["iso3"] == "CHN", column].notna().any()])
