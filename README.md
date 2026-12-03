# Predicting Falcon 9 first-stage landings

IBM Applied Data Science Capstone. SpaceX prices a Falcon 9 launch far below competitors largely because the first
stage is recovered and reused. If we can predict whether the first stage will land, we can estimate the cost of a
launch, which helps a competitor bid against SpaceX.

## Notebooks

| # | Notebook | What it does |
|---|----------|--------------|
| 1 | [Data collection: SpaceX API](notebooks/01_data_collection_api.ipynb) | REST call, JSON normalisation, ID lookups, Falcon 9 filter, imputation |
| 2 | [Data collection: web scraping](notebooks/02_web_scraping.ipynb) | BeautifulSoup parse of the Wikipedia Falcon 9 launch tables |
| 3 | [Data wrangling](notebooks/03_data_wrangling.ipynb) | Landing outcomes → binary `Class` label |
| 4 | [EDA with SQL](notebooks/04_eda_sql.ipynb) | Ten SQL queries on SQLite |
| 5 | [EDA with visualisation](notebooks/05_eda_visualization.ipynb) | Scatter, bar and line charts; one-hot feature engineering |
| 6 | [Interactive map with Folium](notebooks/06_interactive_map_folium.ipynb) | Launch sites, outcome clusters, proximity distances |
| 7 | [Predictive analysis](notebooks/07_predictive_analysis.ipynb) | Logistic regression, SVM, decision tree, KNN with GridSearchCV |
| — | [Plotly Dash app](dash/spacex_dash_app.py) | Site dropdown, success pie chart, payload range slider and scatter |

The presentation: [PDF](presentation/capstone.pdf) · [PowerPoint](presentation/capstone.pptx). It is generated from the course
template by `tools/build_deck.py` (put the template at `presentation/template.pptx`) and exported with `tools/export_pdf.ps1`.

## Results in one line

66.7% of the 90 Falcon 9 launches (2010–2020) landed their first stage; the rate climbed from 0% before 2013 to
about 90% by 2019. The tuned SVM predicts landings with 83% test accuracy (85% mean across 50 cross-validation folds).

## Data sources

* SpaceX REST API v4 (`api.spacexdata.com`). The API was unreachable (HTTP 522) when these notebooks were run on
  2026-12-03, so notebook 1 falls back to IBM's cached copy of the same response and checks it against IBM's snapshot.
* Wikipedia, *List of Falcon 9 and Falcon Heavy launches*, revision 1027686922 (9 June 2021).
* IBM Skills Network course datasets (`Spacex.csv`, `spacex_launch_geo.csv`, `spacex_launch_dash.csv`).

## Run it

```bash
python -m venv .venv && .venv/Scripts/activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
jupyter lab notebooks/
python dash/spacex_dash_app.py                       # then open http://127.0.0.1:8050
```

The notebooks are generated from the percent-format sources in `src/` by `tools/build_notebook.py`, and
`tools/screenshots.py` captures the map and dashboard images in `images/`.
