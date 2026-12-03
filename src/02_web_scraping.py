# %% [markdown]
# # 2 · Data collection by web scraping (Wikipedia)
#
# **Goal:** a second, independent source of Falcon 9 launch records, scraped from the Wikipedia page
# *List of Falcon 9 and Falcon Heavy launches* (revision of 9 June 2021, so results are reproducible).
#
# Pipeline: `requests.get` → `BeautifulSoup` → find the launch tables → read the column names from the header
# → parse every launch row (flight no., date, time, booster, site, payload, mass, orbit, customer, outcome,
# booster landing) → `DataFrame` → CSV.

# %%
import re
import unicodedata
import requests
import pandas as pd
from bs4 import BeautifulSoup

URL = "https://en.wikipedia.org/w/index.php?title=List_of_Falcon_9_and_Falcon_Heavy_launches&oldid=1027686922"
HEADERS = {"User-Agent": "data-science-capstone-notebook/1.0"}

# %% [markdown]
# ## 2.1 Request the page and parse it

# %%
response = requests.get(URL, headers=HEADERS, timeout=30)
print("HTTP", response.status_code)
soup = BeautifulSoup(response.text, "html.parser")
print(soup.title.string)

# %% [markdown]
# ## 2.2 Find the launch tables and extract the column names

# %%
html_tables = soup.find_all("table", class_="wikitable plainrowheaders collapsible")
print(len(html_tables), "launch tables")


def extract_column_from_header(th):
    for tag in th.find_all(["br", "a", "sup"]):
        if tag.name in ("br", "sup"):
            tag.extract()
    name = " ".join(th.get_text(" ", strip=True).split())
    if name and not name.isdigit():
        return name


first_launch_table = html_tables[0]
column_names = [c for c in (extract_column_from_header(th) for th in first_launch_table.find_all("th")) if c]
print(column_names[:12])

# %% [markdown]
# ## 2.3 Parse every launch row
# Each launch is a `<tr>` whose first `<th>` is the flight number; the description row that follows is skipped.

# %%
def clean(cell):
    for sup in cell.find_all("sup"):
        sup.extract()
    text = unicodedata.normalize("NFKC", " ".join(cell.get_text(" ", strip=True).split()))
    return re.sub(r"\s+([,)])", r"\1", text).replace("( ", "(")


def date_time(cell):
    parts = [p.strip() for p in clean(cell).split(",")]
    return parts[0], (parts[1] if len(parts) > 1 else None)


def booster_version(cell):
    words = clean(cell).split(" ")
    return " ".join(words[:2])  # e.g. "F9 v1.0", "F9 B5"


def landing_status(cell):
    text = clean(cell)
    return text.split(" ")[0] if text else None


def payload_mass(cell):
    m = re.search(r"([\d,\.]+)\s*kg", clean(cell))
    return m.group(1).replace(",", "") + " kg" if m else None


launch_dict = {k: [] for k in ["Flight No.", "Date", "Time", "Version Booster", "Launch site", "Payload",
                               "Payload mass", "Orbit", "Customer", "Launch outcome", "Booster landing"]}

for table in html_tables:
    for row in table.find_all("tr"):
        th = row.find("th")
        if th is None or not clean(th).isdigit():
            continue
        cells = row.find_all("td")
        if len(cells) < 9:
            continue
        date, time = date_time(cells[0])
        launch_dict["Flight No."].append(clean(th))
        launch_dict["Date"].append(date)
        launch_dict["Time"].append(time)
        launch_dict["Version Booster"].append(booster_version(cells[1]))
        launch_dict["Launch site"].append(clean(cells[2]))
        launch_dict["Payload"].append(clean(cells[3]))
        launch_dict["Payload mass"].append(payload_mass(cells[4]))
        launch_dict["Orbit"].append(clean(cells[5]))
        launch_dict["Customer"].append(clean(cells[6]))
        launch_dict["Launch outcome"].append(clean(cells[7]))
        launch_dict["Booster landing"].append(landing_status(cells[8]))

df = pd.DataFrame(launch_dict)
print(df.shape)
df.head(10)

# %% [markdown]
# ## 2.4 Quick checks and save

# %%
print("Launch outcomes:\n", df["Launch outcome"].value_counts(), "\n")
print("Booster landing:\n", df["Booster landing"].value_counts())

# %%
df.to_csv("../data/spacex_web_scraped.csv", index=False)
print("Saved", len(df), "rows to data/spacex_web_scraped.csv")
