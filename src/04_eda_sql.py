# %% [markdown]
# # 4 · Exploratory data analysis with SQL
#
# The course launch table (101 Falcon 9 launches, 2010–2020) is loaded into an SQLite database
# as `SPACEXTBL`, and every question is answered with one SQL query. Rows with a null date are dropped into
# `SPACEXTABLE`, as in the course lab.

# %%
import sqlite3
import pandas as pd

pd.set_option("display.max_colwidth", 60)
con = sqlite3.connect("../data/my_data1.db")
pd.read_csv("../data/Spacex.csv").to_sql("SPACEXTBL", con, if_exists="replace", index=False)
con.execute("DROP TABLE IF EXISTS SPACEXTABLE")
con.execute("CREATE TABLE SPACEXTABLE AS SELECT * FROM SPACEXTBL WHERE Date IS NOT NULL")


def sql(query):
    """Run a query and show the result as a DataFrame."""
    print(query.strip())
    return pd.read_sql_query(query, con)


sql("SELECT COUNT(*) AS rows FROM SPACEXTABLE")

# %% [markdown]
# ## Task 1 · Names of the unique launch sites

# %%
sql("SELECT DISTINCT Launch_Site FROM SPACEXTABLE")

# %% [markdown]
# ## Task 2 · Five records where the launch site begins with `CCA`

# %%
sql("SELECT * FROM SPACEXTABLE WHERE Launch_Site LIKE 'CCA%' LIMIT 5")

# %% [markdown]
# ## Task 3 · Total payload mass carried by boosters launched for NASA (CRS)

# %%
sql("SELECT SUM(PAYLOAD_MASS__KG_) AS total_payload_kg FROM SPACEXTABLE WHERE Customer = 'NASA (CRS)'")

# %% [markdown]
# ## Task 4 · Average payload mass carried by booster version F9 v1.1

# %%
sql("SELECT AVG(PAYLOAD_MASS__KG_) AS avg_payload_kg FROM SPACEXTABLE WHERE Booster_Version = 'F9 v1.1'")

# %% [markdown]
# ## Task 5 · Date of the first successful landing on a ground pad

# %%
sql("SELECT MIN(Date) AS first_ground_pad_success FROM SPACEXTABLE "
    "WHERE Landing_Outcome = 'Success (ground pad)'")

# %% [markdown]
# ## Task 6 · Boosters that landed on a drone ship with a payload between 4,000 and 6,000 kg

# %%
sql("SELECT Booster_Version, PAYLOAD_MASS__KG_ FROM SPACEXTABLE "
    "WHERE Landing_Outcome = 'Success (drone ship)' AND PAYLOAD_MASS__KG_ > 4000 AND PAYLOAD_MASS__KG_ < 6000")

# %% [markdown]
# ## Task 7 · Total number of successful and failed mission outcomes

# %%
sql("""
SELECT CASE WHEN Mission_Outcome LIKE 'Success%' THEN 'Success' ELSE 'Failure' END AS outcome,
       COUNT(*) AS missions
FROM SPACEXTABLE GROUP BY outcome
""")

# %%
sql("SELECT Mission_Outcome, COUNT(*) AS missions FROM SPACEXTABLE GROUP BY Mission_Outcome")

# %% [markdown]
# ## Task 8 · Boosters that carried the maximum payload mass (subquery)

# %%
sql("SELECT DISTINCT Booster_Version, PAYLOAD_MASS__KG_ FROM SPACEXTABLE "
    "WHERE PAYLOAD_MASS__KG_ = (SELECT MAX(PAYLOAD_MASS__KG_) FROM SPACEXTABLE)")

# %% [markdown]
# ## Task 9 · 2015 launches with a failed drone-ship landing: month, booster and site

# %%
sql("""
SELECT substr(Date, 6, 2) AS month, Landing_Outcome, Booster_Version, Launch_Site
FROM SPACEXTABLE
WHERE substr(Date, 1, 4) = '2015' AND Landing_Outcome = 'Failure (drone ship)'
""")

# %% [markdown]
# ## Task 10 · Rank landing outcomes between 2010-06-04 and 2017-03-20

# %%
sql("""
SELECT Landing_Outcome, COUNT(*) AS outcomes
FROM SPACEXTABLE
WHERE Date BETWEEN '2010-06-04' AND '2017-03-20'
GROUP BY Landing_Outcome
ORDER BY outcomes DESC
""")

# %% [markdown]
# ## Extra · Landing success by launch site (all years)

# %%
sql("""
SELECT Launch_Site,
       COUNT(*) AS launches,
       SUM(CASE WHEN Landing_Outcome LIKE 'Success%' THEN 1 ELSE 0 END) AS landed,
       ROUND(100.0 * SUM(CASE WHEN Landing_Outcome LIKE 'Success%' THEN 1 ELSE 0 END) / COUNT(*), 1) AS landed_pct
FROM SPACEXTABLE GROUP BY Launch_Site ORDER BY landed_pct DESC
""")
