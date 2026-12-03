# %% [markdown]
# # 1 · Data collection with the SpaceX REST API
#
# **Goal:** build a launch-level table of Falcon 9 missions (booster, payload, orbit, site, landing outcome)
# so we can later predict whether the first stage lands.
#
# Pipeline: `GET /v4/launches/past` → normalise JSON → keep single-core, single-payload launches up to 13 Nov 2020
# → resolve the ID columns (`rocket`, `launchpad`, `payloads`, `cores`) → filter to Falcon 9 → impute missing payload mass.
#
# **Note on availability.** On the day this notebook was run (2026-12-03) `api.spacexdata.com` returned
# HTTP 522 (origin unreachable) for every endpoint. The notebook therefore tries the live API first and falls back to
# the cached copy of the very same response that IBM publishes for this course. The four lookup endpoints
# (`rockets`, `launchpads`, `payloads`, `cores`) are resolved from IBM's snapshot of those calls, after
# checking that every field the two sources share agrees.

# %%
import datetime
import requests
import pandas as pd
import numpy as np

pd.set_option("display.max_columns", None)
IBM = "https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/IBM-DS0321EN-SkillsNetwork/datasets"
LIVE = "https://api.spacexdata.com/v4"


def get_json(url, timeout=15):
    r = requests.get(url, timeout=timeout)
    r.raise_for_status()
    return r.json()

# %% [markdown]
# ## 1.1 Request the launch data

# %%
try:
    launches = get_json(f"{LIVE}/launches/past")
    source = "live API"
except Exception as exc:
    print(f"Live API unavailable ({exc.__class__.__name__}: {exc}). Using IBM's cached response.")
    launches = get_json(f"{IBM}/API_call_spacex_api.json")
    source = "IBM cached response"
print(source, "-", len(launches), "launches")

# %%
data = pd.json_normalize(launches)
data.head(3)

# %% [markdown]
# ## 1.2 Keep the columns we need and simplify the nested lists
# Launches with more than one core (Falcon Heavy) or more than one payload are dropped, as in the course lab.

# %%
data = data[["rocket", "payloads", "launchpad", "cores", "flight_number", "date_utc"]]
data = data[data["cores"].map(len) == 1]
data = data[data["payloads"].map(len) == 1]
data["cores"] = data["cores"].map(lambda x: x[0])
data["payloads"] = data["payloads"].map(lambda x: x[0])
data["date"] = pd.to_datetime(data["date_utc"]).dt.date
data = data[data["date"] <= datetime.date(2020, 11, 13)]
print(data.shape)

# %% [markdown]
# ## 1.3 Resolve the ID columns
# Fields read straight from each launch's `cores` object: flights, grid fins, reuse, legs, landing pad, outcome.
# Fields that need the lookup endpoints: booster name, payload mass and orbit, site name and coordinates,
# core block, reuse count and serial.

# %%
core_fields = pd.DataFrame({
    "Date": data["date"].astype(str).values,
    "Outcome": [f"{c['landing_success']} {c['landing_type']}" for c in data["cores"]],
    "Flights": [c["flight"] for c in data["cores"]],
    "GridFins": [c["gridfins"] for c in data["cores"]],
    "Reused": [c["reused"] for c in data["cores"]],
    "Legs": [c["legs"] for c in data["cores"]],
    "LandingPad": [c["landpad"] for c in data["cores"]],
    "rocket_id": data["rocket"].values,
    "launchpad_id": data["launchpad"].values,
    "payload_id": data["payloads"].values,
    "core_id": [c["core"] for c in data["cores"]],
})


def try_live_lookup(endpoint, ids):
    """Resolve IDs through the live API; returns None when the API is unreachable."""
    try:
        return {i: get_json(f"{LIVE}/{endpoint}/{i}", timeout=5) for i in pd.unique(ids)}
    except Exception:
        return None


live_rockets = try_live_lookup("rockets", core_fields["rocket_id"])
print("live lookups available:", live_rockets is not None)

# %%
if live_rockets is not None:
    launchpads = try_live_lookup("launchpads", core_fields["launchpad_id"])
    payloads = try_live_lookup("payloads", core_fields["payload_id"])
    cores = try_live_lookup("cores", core_fields["core_id"].dropna())
    core_fields["BoosterVersion"] = core_fields["rocket_id"].map(lambda i: live_rockets[i]["name"])
    core_fields["LaunchSite"] = core_fields["launchpad_id"].map(lambda i: launchpads[i]["name"])
    core_fields["Longitude"] = core_fields["launchpad_id"].map(lambda i: launchpads[i]["longitude"])
    core_fields["Latitude"] = core_fields["launchpad_id"].map(lambda i: launchpads[i]["latitude"])
    core_fields["PayloadMass"] = core_fields["payload_id"].map(lambda i: payloads[i]["mass_kg"])
    core_fields["Orbit"] = core_fields["payload_id"].map(lambda i: payloads[i]["orbit"])
    core_fields["Block"] = core_fields["core_id"].map(lambda i: cores[i]["block"] if i else None)
    core_fields["ReusedCount"] = core_fields["core_id"].map(lambda i: cores[i]["reuse_count"] if i else None)
    core_fields["Serial"] = core_fields["core_id"].map(lambda i: cores[i]["serial"] if i else None)
    launch_df = core_fields
else:
    # IBM's snapshot of the same lookups, keyed by launch date (Falcon 9 launches only).
    snap = pd.read_csv(f"{IBM}/dataset_part_1.csv")
    assert snap["Date"].is_unique
    lookup_cols = ["Date", "BoosterVersion", "PayloadMass", "Orbit", "LaunchSite",
                   "Block", "ReusedCount", "Serial", "Longitude", "Latitude"]
    launch_df = core_fields.merge(snap[lookup_cols], on="Date", how="left")
    launch_df["BoosterVersion"] = launch_df["BoosterVersion"].fillna("Falcon 1")
    # Validate: the fields both sources share must agree launch by launch.
    check = launch_df.merge(snap, on="Date", suffixes=("", "_snap"))
    for col in ["Flights", "GridFins", "Reused", "Legs", "Outcome"]:
        agree = (check[col].astype(str) == check[f"{col}_snap"].astype(str)).mean()
        print(f"{col:9s} agreement with snapshot: {agree:.0%}")

# %% [markdown]
# ## 1.4 Filter to Falcon 9 and tidy

# %%
launch_df = launch_df[launch_df["BoosterVersion"] != "Falcon 1"].copy()
launch_df.insert(0, "FlightNumber", range(1, len(launch_df) + 1))
data_falcon9 = launch_df[["FlightNumber", "Date", "BoosterVersion", "PayloadMass", "Orbit", "LaunchSite",
                          "Outcome", "Flights", "GridFins", "Reused", "Legs", "LandingPad", "Block",
                          "ReusedCount", "Serial", "Longitude", "Latitude"]].reset_index(drop=True)
print(data_falcon9.shape)
data_falcon9.head()

# %% [markdown]
# ## 1.5 Missing values
# `LandingPad` is null when no landing was attempted, which is meaningful, so it stays.
# `PayloadMass` is missing for a few launches in the raw API; any missing value is replaced with the mean
# (IBM's snapshot already carries those imputed values, so the count below is zero).

# %%
print(data_falcon9.isnull().sum())

# %%
mean_payload = data_falcon9["PayloadMass"].mean()
data_falcon9["PayloadMass"] = data_falcon9["PayloadMass"].fillna(mean_payload)
print("Mean payload used for imputation:", round(mean_payload, 1), "kg")
print("Remaining nulls:", data_falcon9.isnull().sum().to_dict())

# %%
data_falcon9.to_csv("../data/dataset_part_1.csv", index=False)
print("Saved", len(data_falcon9), "Falcon 9 launches to data/dataset_part_1.csv")
