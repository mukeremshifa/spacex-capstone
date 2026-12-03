"""SpaceX launch records dashboard (Plotly Dash).

Run:  python dash/spacex_dash_app.py   then open http://127.0.0.1:8050
A site dropdown drives a success pie chart; a payload range slider and the same dropdown drive a
payload vs. outcome scatter plot coloured by booster version.
"""
import os
import pandas as pd
import plotly.express as px
from dash import Dash, dcc, html, Input, Output

HERE = os.path.dirname(os.path.abspath(__file__))
spacex_df = pd.read_csv(os.path.join(HERE, "..", "data", "spacex_launch_dash.csv"))
max_payload = spacex_df["Payload Mass (kg)"].max()
min_payload = spacex_df["Payload Mass (kg)"].min()

sites = [{"label": "All Sites", "value": "ALL"}] + [
    {"label": s, "value": s} for s in sorted(spacex_df["Launch Site"].unique())
]

# Fixed colours so a booster keeps its colour whatever the filter.
BOOSTERS = ["v1.0", "v1.1", "FT", "B4", "B5"]
BOOSTER_COLORS = dict(zip(BOOSTERS, ["#7f7f7f", "#d1495b", "#00798c", "#edae49", "#6a4c93"]))

app = Dash(__name__)
app.title = "SpaceX Launch Records Dashboard"
app.layout = html.Div(style={"fontFamily": "Segoe UI, Arial, sans-serif", "padding": "10px 30px"}, children=[
    html.H1("SpaceX Launch Records Dashboard", style={"textAlign": "center", "color": "#503D36", "fontSize": 36}),
    dcc.Dropdown(id="site-dropdown", options=sites, value="ALL",
                 placeholder="Select a launch site here", searchable=True, clearable=False),
    html.Br(),
    html.Div(dcc.Graph(id="success-pie-chart")),
    html.Br(),
    html.Div(id="scatter-section", children=[
        html.P("Payload range (kg):"),
        dcc.RangeSlider(id="payload-slider", min=0, max=10000, step=1000,
                        marks={i: str(i) for i in range(0, 10001, 1000)},
                        value=[min_payload, max_payload]),
        dcc.Graph(id="success-payload-scatter-chart"),
    ]),
])


@app.callback(Output("success-pie-chart", "figure"), Input("site-dropdown", "value"))
def get_pie_chart(entered_site):
    if entered_site in (None, "ALL"):
        df = spacex_df[spacex_df["class"] == 1].groupby("Launch Site").size().reset_index(name="successes")
        return px.pie(df, values="successes", names="Launch Site",
                      title="Share of all successful launches, by site")
    df = spacex_df[spacex_df["Launch Site"] == entered_site]["class"].value_counts().reset_index()
    df.columns = ["class", "count"]
    df["outcome"] = df["class"].map({1: "Success", 0: "Failure"})
    return px.pie(df, values="count", names="outcome", color="outcome",
                  color_discrete_map={"Success": "#00798c", "Failure": "#d1495b"},
                  title=f"Launch outcomes for site {entered_site}")


@app.callback(Output("success-payload-scatter-chart", "figure"),
              [Input("site-dropdown", "value"), Input("payload-slider", "value")])
def get_scatter_chart(entered_site, payload_range):
    low, high = payload_range
    df = spacex_df[spacex_df["Payload Mass (kg)"].between(low, high)]
    title = "Payload vs. outcome for all sites"
    if entered_site not in (None, "ALL"):
        df = df[df["Launch Site"] == entered_site]
        title = f"Payload vs. outcome for {entered_site}"
    fig = px.scatter(df, x="Payload Mass (kg)", y="class", color="Booster Version Category",
                     category_orders={"Booster Version Category": BOOSTERS},
                     color_discrete_map=BOOSTER_COLORS,
                     title=f"{title} ({low:,.0f}–{high:,.0f} kg)")
    fig.update_traces(marker=dict(size=12, opacity=0.8))
    fig.update_yaxes(tickvals=[0, 1], ticktext=["Failure (0)", "Success (1)"])
    return fig


if __name__ == "__main__":
    app.run(debug=False, port=int(os.environ.get("PORT", 8050)))
