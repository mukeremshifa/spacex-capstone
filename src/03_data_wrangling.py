# %% [markdown]
# # 3 · Data wrangling
#
# **Goal:** turn the free-text landing `Outcome` into a binary training label, `Class`
# (1 = the first stage landed, 0 = it did not), and profile the categorical columns.
#
# `Outcome` combines *whether the landing succeeded* (`True`/`False`/`None`) with *where it was attempted*:
# `ASDS` (drone ship), `RTLS` (return to launch site, ground pad) or `Ocean` (controlled splash-down).

# %%
import pandas as pd
import numpy as np

df = pd.read_csv("../data/dataset_part_1.csv")
print(df.shape)
df.head()

# %% [markdown]
# ## 3.1 Missing values and data types

# %%
print((df.isnull().sum() / len(df) * 100).round(1).to_string())
df.dtypes

# %% [markdown]
# ## 3.2 Launches per site, per orbit, and the landing outcomes

# %%
print(df["LaunchSite"].value_counts(), "\n")
print(df["Orbit"].value_counts(), "\n")
landing_outcomes = df["Outcome"].value_counts()
print(landing_outcomes)

# %% [markdown]
# ## 3.3 Create the `Class` label
# An outcome is *bad* when the landing was not successful (`False …`) or not attempted (`None …`).

# %%
for i, outcome in enumerate(landing_outcomes.keys()):
    print(i, outcome)
bad_outcomes = {o for o in landing_outcomes.keys() if not o.startswith("True")}
print("\nBad outcomes:", sorted(bad_outcomes))

# %%
df["Class"] = np.where(df["Outcome"].isin(bad_outcomes), 0, 1)
print(df["Class"].value_counts())
print(f"\nOverall first-stage landing success rate: {df['Class'].mean():.2%}")

# %% [markdown]
# ## 3.4 Cross-check against the course reference file and save

# %%
ref = pd.read_csv("https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/"
                  "IBM-DS0321EN-SkillsNetwork/datasets/dataset_part_2.csv")
print("Class labels identical to IBM reference:", (ref["Class"].values == df["Class"].values).all())
df.to_csv("../data/dataset_part_2.csv", index=False)
print("Saved data/dataset_part_2.csv", df.shape)
