# %% [markdown]
# # 5 · Exploratory data analysis with visualisation
#
# Which launch attributes are associated with a successful first-stage landing (`Class` = 1)?
# Scatter plots show how two variables interact with the outcome; a bar chart compares success rates
# across orbits; a line chart shows the trend over time. The notebook ends with feature engineering
# (one-hot encoding) for the models.

# %%
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

df = pd.read_csv("../data/dataset_part_2.csv")
IMG = "../images/"
sns.set_theme(style="whitegrid", context="talk")
PALETTE = {0: "#d1495b", 1: "#00798c"}


def save(name):
    plt.tight_layout()
    plt.savefig(IMG + name, dpi=150, bbox_inches="tight")
    plt.show()

# %% [markdown]
# ## 5.1 Flight number vs. payload mass

# %%
sns.catplot(data=df, x="FlightNumber", y="PayloadMass", hue="Class", palette=PALETTE, aspect=4, height=5, s=90)
plt.xlabel("Flight number"); plt.ylabel("Payload mass (kg)")
save("eda_flight_vs_payload.png")

# %% [markdown]
# ## 5.2 Flight number vs. launch site

# %%
plt.figure(figsize=(14, 5))
sns.stripplot(data=df, x="FlightNumber", y="LaunchSite", hue="Class", palette=PALETTE, size=10, jitter=0.15)
plt.xlabel("Flight number"); plt.ylabel("Launch site"); plt.legend(title="Class", loc="lower right")
save("eda_flight_vs_site.png")

# %% [markdown]
# ## 5.3 Payload mass vs. launch site

# %%
plt.figure(figsize=(14, 5))
sns.stripplot(data=df, x="PayloadMass", y="LaunchSite", hue="Class", palette=PALETTE, size=10, jitter=0.15)
plt.xlabel("Payload mass (kg)"); plt.ylabel("Launch site"); plt.legend(title="Class", loc="lower right")
save("eda_payload_vs_site.png")

# %% [markdown]
# ## 5.4 Success rate by orbit type

# %%
orbit_rate = df.groupby("Orbit")["Class"].agg(["mean", "count"]).sort_values("mean", ascending=False)
plt.figure(figsize=(14, 5))
bars = plt.bar(orbit_rate.index, orbit_rate["mean"], color="#00798c")
for b, (rate, n) in zip(bars, orbit_rate.values):
    plt.text(b.get_x() + b.get_width() / 2, rate + 0.02, f"{rate:.0%}\nn={int(n)}", ha="center", fontsize=11)
plt.ylim(0, 1.2); plt.ylabel("Landing success rate"); plt.xlabel("Orbit")
save("eda_success_by_orbit.png")
orbit_rate

# %% [markdown]
# ## 5.5 Flight number vs. orbit type

# %%
plt.figure(figsize=(14, 6))
sns.stripplot(data=df, x="FlightNumber", y="Orbit", hue="Class", palette=PALETTE, size=10, jitter=0.1)
plt.xlabel("Flight number"); plt.ylabel("Orbit"); plt.legend(title="Class", loc="lower right")
save("eda_flight_vs_orbit.png")

# %% [markdown]
# ## 5.6 Payload mass vs. orbit type

# %%
plt.figure(figsize=(14, 6))
sns.stripplot(data=df, x="PayloadMass", y="Orbit", hue="Class", palette=PALETTE, size=10, jitter=0.1)
plt.xlabel("Payload mass (kg)"); plt.ylabel("Orbit"); plt.legend(title="Class", loc="lower right")
save("eda_payload_vs_orbit.png")

# %% [markdown]
# ## 5.7 Yearly trend of the landing success rate

# %%
df["Year"] = pd.to_datetime(df["Date"]).dt.year
yearly = df.groupby("Year")["Class"].mean()
plt.figure(figsize=(14, 5))
plt.plot(yearly.index, yearly.values, marker="o", color="#00798c", linewidth=3, markersize=10)
for x, y in yearly.items():
    plt.text(x, y + 0.04, f"{y:.0%}", ha="center", fontsize=11)
plt.ylim(-0.05, 1.1); plt.ylabel("Landing success rate"); plt.xlabel("Year")
save("eda_yearly_trend.png")
yearly.round(2)

# %% [markdown]
# ## 5.8 Extra · Does re-flying a booster hurt? Success rate by booster flight count

# %%
by_flights = df.groupby("Flights")["Class"].agg(["mean", "count"])
plt.figure(figsize=(10, 5))
plt.bar(by_flights.index.astype(str), by_flights["mean"], color="#edae49")
for i, (rate, n) in enumerate(by_flights.values):
    plt.text(i, rate + 0.02, f"{rate:.0%}\nn={int(n)}", ha="center", fontsize=11)
plt.ylim(0, 1.25); plt.xlabel("Flight number of this booster"); plt.ylabel("Landing success rate")
save("eda_success_by_reuse.png")

# %% [markdown]
# ## 5.9 Feature engineering
# Keep the features that the plots suggest matter, and one-hot encode the categorical ones.

# %%
features = df[["FlightNumber", "PayloadMass", "Orbit", "LaunchSite", "Flights", "GridFins", "Reused", "Legs",
               "LandingPad", "Block", "ReusedCount", "Serial"]]
features_one_hot = pd.get_dummies(features, columns=["Orbit", "LaunchSite", "LandingPad", "Serial"])
features_one_hot = features_one_hot.astype("float64")
print(features_one_hot.shape)
features_one_hot.to_csv("../data/dataset_part_3.csv", index=False)
features_one_hot.head()
