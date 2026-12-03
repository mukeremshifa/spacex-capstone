# %% [markdown]
# # 6 · Launch-site location analysis with Folium
#
# Questions: where are the launch sites, how do outcomes differ by site, and what is near each site
# (coast, railway, highway, city)? Three interactive maps answer them; each is also saved as HTML in `maps/`.

# %%
import folium
import pandas as pd
from math import sin, cos, sqrt, atan2, radians
from folium.plugins import MarkerCluster, MousePosition
from folium.features import DivIcon

spacex_df = pd.read_csv("../data/spacex_launch_geo.csv")
spacex_df = spacex_df[["Launch Site", "Lat", "Long", "class"]]
launch_sites_df = spacex_df.groupby("Launch Site", as_index=False).first()[["Launch Site", "Lat", "Long"]]
launch_sites_df

# %% [markdown]
# ## 6.1 All launch sites on a map
# A circle and a text label per site. NASA Johnson Space Center (Houston) is added as a reference point.

# %%
nasa = [29.559684888503615, -95.0830971930759]
site_map = folium.Map(location=[32, -98], zoom_start=4)
folium.Circle(nasa, radius=1000, color="#d35400", fill=True).add_child(folium.Popup("NASA Johnson Space Center")).add_to(site_map)
folium.map.Marker(nasa, icon=DivIcon(icon_size=(20, 20), icon_anchor=(0, 0),
    html='<div style="font-size:12px;color:#d35400;"><b>NASA JSC</b></div>')).add_to(site_map)

# The three Florida pads are ~7 km apart, so their labels are stacked to stay readable at this zoom.
label_offset = {"CCAFS LC-40": 34, "CCAFS SLC-40": 16, "KSC LC-39A": -2, "VAFB SLC-4E": 16}
for _, site in launch_sites_df.iterrows():
    coord = [site["Lat"], site["Long"]]
    folium.Circle(coord, radius=50000, color="#00798c", fill=True, fill_opacity=0.2).add_to(site_map)
    folium.Marker(coord, popup=site["Launch Site"]).add_to(site_map)
    folium.map.Marker(coord, icon=DivIcon(icon_size=(20, 20), icon_anchor=(-14, label_offset[site["Launch Site"]]),
        html=f'<div style="font-size:13px;color:#00465a;white-space:nowrap;"><b>{site["Launch Site"]}</b></div>')).add_to(site_map)
site_map.save("../maps/map1_launch_sites.html")
site_map

# %% [markdown]
# ## 6.2 Success (green) and failed (red) launches per site
# A `MarkerCluster` groups launches that share coordinates; zooming in splits them into coloured markers.

# %%
spacex_df["marker_color"] = spacex_df["class"].map({1: "green", 0: "red"})
outcome_map = folium.Map(location=[28.5665, -80.6], zoom_start=12)
cluster = MarkerCluster(options={"spiderfyOnMaxZoom": True}).add_to(outcome_map)
for _, rec in spacex_df.iterrows():
    folium.Marker([rec["Lat"], rec["Long"]],
                  icon=folium.Icon(color="white", icon_color=rec["marker_color"], icon="rocket", prefix="fa"),
                  popup=f'{rec["Launch Site"]}: {"success" if rec["class"] else "failure"}').add_to(cluster)
for _, site in launch_sites_df.iterrows():
    folium.map.Marker([site["Lat"], site["Long"]], icon=DivIcon(icon_size=(20, 20), icon_anchor=(-30, 10),
        html=f'<div style="font-size:12px;color:#00465a;white-space:nowrap;"><b>{site["Launch Site"]}</b></div>')).add_to(outcome_map)
outcome_map.save("../maps/map2_outcomes.html")
outcome_map

# %%
spacex_df.groupby("Launch Site")["class"].agg(launches="count", successes="sum", success_rate="mean").round(2)

# %% [markdown]
# ## 6.3 Distances from CCAFS SLC-40 to its proximities
# Points on the coastline, railway, highway and nearest city were read off the map with `MousePosition`;
# distances use the haversine formula.

# %%
def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6373.0
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))


site = launch_sites_df.set_index("Launch Site").loc["CCAFS SLC-40"]
site_coord = [site["Lat"], site["Long"]]
proximities = {
    # name: (point, colour, label anchor in pixels)
    "Coastline": ([28.56367, -80.56795], "#1f77b4", (-8, -8)),
    "Railway": ([28.57206, -80.58527], "#8c564b", (150, 20)),
    "Highway (Samuel C. Phillips Pkwy)": ([28.56335, -80.57086], "#555555", (-8, 30)),
    "City (Cape Canaveral)": ([28.40072, -80.60415], "#9467bd", (-8, 0)),
}

prox_map = folium.Map(location=site_coord, zoom_start=15)
MousePosition(position="topright", separator=" | ", prefix="Lat | Long:",
              lat_formatter="function(num) {return L.Util.formatNum(num, 5);};",
              lng_formatter="function(num) {return L.Util.formatNum(num, 5);};").add_to(prox_map)
folium.Marker(site_coord, popup="CCAFS SLC-40", icon=folium.Icon(color="blue", icon="rocket", prefix="fa")).add_to(prox_map)

rows = []
for name, (coord, color, anchor) in proximities.items():
    km = calculate_distance(*site_coord, *coord)
    rows.append({"proximity": name, "distance_km": round(km, 2)})
    folium.PolyLine([site_coord, coord], weight=3, color=color).add_to(prox_map)
    folium.Marker(coord, icon=DivIcon(icon_size=(20, 20), icon_anchor=anchor,
        html=f'<div style="font-size:14px;color:{color};white-space:nowrap;background:rgba(255,255,255,.8);padding:1px 4px;"><b>{name}: {km:.2f} km</b></div>')).add_to(prox_map)
prox_map.save("../maps/map3_proximities.html")
distances = pd.DataFrame(rows)
distances

# %%
prox_map.fit_bounds([[28.39, -80.62], [28.58, -80.55]])
prox_map.save("../maps/map3_proximities_city.html")
prox_map

# %% [markdown]
# ## 6.4 Findings
# * All four sites are close to the coast (east coast of Florida, Vandenberg in California) so launches fly over
#   the ocean and first stages can land on drone ships or splash down away from people.
# * Sites are close to the equator as far as the US allows (Florida, about 28.5° N), which gives eastward launches
#   extra speed from Earth's rotation.
# * Each site sits next to a railway and a highway for moving heavy hardware, but keeps a safe distance from cities
#   (Cape Canaveral city is about 18 km from SLC-40).
# * KSC LC-39A has the highest share of successful landings in this sample; CCAFS LC-40 has the most launches,
#   many of them early, failed attempts.
