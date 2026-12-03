"""Fill the course template with this project's results: presentation/template.pptx -> presentation/capstone.pptx.

Every content slide keeps the template's title and page number; the template's instruction boxes are replaced with
real content. Extra slides (beyond the template) are copies of a template content slide, inserted where they belong.
"""
import copy
import pathlib
import sqlite3

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Pt

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMG = ROOT / "images"
REPO = "https://github.com/mukeremshifa/spacex-capstone"
NB = REPO + "/blob/main/notebooks/"
NAME, DATE = "Mukerem Shifa", "3 December 2026"

BLUE, DARK, INK, GREY = RGBColor(0x0F, 0x62, 0xFE), RGBColor(0x00, 0x2D, 0x9C), RGBColor(0x1F, 0x1F, 0x1F), RGBColor(0x55, 0x5B, 0x66)
TEAL, RED, AMBER, LIGHT = RGBColor(0x00, 0x79, 0x8C), RGBColor(0xD1, 0x49, 0x5B), RGBColor(0xED, 0xAE, 0x49), RGBColor(0xE5, 0xEE, 0xFF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation(ROOT / "presentation" / "template.pptx")
S = list(prs.slides)  # template slides, 0-based


# ---------------------------------------------------------------- helpers
def slide(n):
    return S[n - 1]


def clear(s, title=None):
    """Remove everything except the title text box and the page-number placeholder."""
    for sh in list(s.shapes):
        keep = sh.name.startswith("Title") or (sh.is_placeholder and sh.placeholder_format.type == 13)
        if not keep:
            sh._element.getparent().remove(sh._element)
    if title:
        set_title(s, title)
    return s


def set_title(s, text):
    for sh in s.shapes:
        if sh.name.startswith("Title"):
            p = sh.text_frame.paragraphs[0]
            for r in p.runs[1:]:
                r._r.getparent().remove(r._r)
            p.runs[0].text = text
            for extra in sh.text_frame.paragraphs[1:]:
                extra._p.getparent().remove(extra._p)


def text(s, items, l, t, w, h, size=14, color=INK, bullet=True, spacing=6, anchor=MSO_ANCHOR.TOP):
    """items: str | (bold, rest) | ("  sub", ...) for level 1. Returns the shape."""
    box = s.shapes.add_textbox(Pt(l), Pt(t), Pt(w), Pt(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        level = 0
        if isinstance(item, str) and item.startswith("  "):
            level, item = 1, item.strip()
        bold, rest = (item if isinstance(item, tuple) else (None, item))
        p.space_after = Pt(spacing)
        sz = size - 2 * level
        prefix = ("•  " if level == 0 else "–  ") if bullet else ""
        if prefix:
            r = p.add_run(); r.text = prefix; r.font.size = Pt(sz); r.font.color.rgb = BLUE
        if level:
            p.level = 1
        if bold:
            r = p.add_run(); r.text = bold + (" " if rest else ""); r.font.bold = True; r.font.size = Pt(sz); r.font.color.rgb = color
        if rest:
            r = p.add_run(); r.text = rest; r.font.size = Pt(sz); r.font.color.rgb = color
    return box


def image(s, name, l, t, w, h, border=False):
    from PIL import Image
    iw, ih = Image.open(IMG / name).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    pic = s.shapes.add_picture(str(IMG / name), Pt(l + (w - pw) / 2), Pt(t + (h - ph) / 2), Pt(pw), Pt(ph))
    if border:
        pic.line.color.rgb = RGBColor(0xC8, 0xCF, 0xDA); pic.line.width = Pt(0.75)
    return pic


def box(s, l, t, w, h, fill=LIGHT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    b = s.shapes.add_shape(shape, Pt(l), Pt(t), Pt(w), Pt(h))
    b.fill.solid(); b.fill.fore_color.rgb = fill
    if line is None:
        b.line.fill.background()
    else:
        b.line.color.rgb = line; b.line.width = Pt(1)
    b.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        b.adjustments[0] = 0.12
    return b


def label(shape, txt, size=12, color=INK, bold=False, align=PP_ALIGN.CENTER):
    tf = shape.text_frame
    tf.clear(); tf.word_wrap = True
    tf.margin_left = tf.margin_right = Pt(5); tf.margin_top = tf.margin_bottom = Pt(2)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, line in enumerate(txt.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = line; r.font.size = Pt(size); r.font.color.rgb = color
        r.font.bold = bold if i == 0 else False


def arrow(s, x1, y1, x2, y2, color=BLUE):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Pt(x1), Pt(y1), Pt(x2), Pt(y2))
    c.line.color.rgb = color; c.line.width = Pt(1.75)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)


def flow(s, steps, l, t, w, step_h=34, gap=12, size=11, colors=None):
    """Vertical flowchart; steps are 'Bold first line\\nsecond line'."""
    y = t
    for i, st in enumerate(steps):
        fill = (colors[i] if colors else (DARK if i in (0, len(steps) - 1) else LIGHT))
        b = box(s, l, y, w, step_h, fill=fill)
        label(b, st, size=size, color=WHITE if fill in (DARK, TEAL, RED) else INK, bold=True)
        if i < len(steps) - 1:
            arrow(s, l + w / 2, y + step_h, l + w / 2, y + step_h + gap)
        y += step_h + gap
    return y


def hflow(s, steps, l, t, total_w, h=58, gap=16, size=11):
    w = (total_w - gap * (len(steps) - 1)) / len(steps)
    for i, st in enumerate(steps):
        x = l + i * (w + gap)
        fill = DARK if i in (0, len(steps) - 1) else LIGHT
        b = box(s, x, t, w, h, fill=fill)
        label(b, st, size=size, color=WHITE if fill == DARK else INK, bold=True)
        if i < len(steps) - 1:
            arrow(s, x + w, t + h / 2, x + w + gap, t + h / 2)


def link(s, url, caption="GitHub notebook:", t=482, l=61):
    tb = s.shapes.add_textbox(Pt(l), Pt(t), Pt(620), Pt(20))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run(); r.text = caption + " "; r.font.size = Pt(10); r.font.color.rgb = GREY; r.font.bold = True
    r = p.add_run(); r.text = url; r.font.size = Pt(10); r.font.color.rgb = BLUE
    r.hyperlink.address = url


def callout(s, txt, l, t, w, h, size=12, fill=LIGHT, title=None):
    b = box(s, l, t, w, h, fill=fill)
    tf = b.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Pt(10); tf.margin_top = tf.margin_bottom = Pt(6)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    first = True
    inline = bool(title) and title.endswith(" ")  # "Takeaway: " runs into the text on the same line
    if title:
        p = tf.paragraphs[0]; r = p.add_run(); r.text = title; r.font.bold = True; r.font.size = Pt(size); r.font.color.rgb = DARK
        first = inline
    for line in txt.split("\n"):
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        r = p.add_run(); r.text = line; r.font.size = Pt(size); r.font.color.rgb = INK
        p.space_after = Pt(3)
    return b


def card(s, value, caption, l, t, w, h, color=DARK):
    b = box(s, l, t, w, h, fill=WHITE, line=RGBColor(0xD0, 0xD7, 0xE2))
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = value; r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = color
    p = tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = caption; r.font.size = Pt(11); r.font.color.rgb = GREY


def table(s, df, l, t, w, h, size=10, col_w=None):
    rows, cols = df.shape[0] + 1, df.shape[1]
    gt = s.shapes.add_table(rows, cols, Pt(l), Pt(t), Pt(w), Pt(h)).table
    if col_w:
        for i, cw in enumerate(col_w):
            gt.columns[i].width = Pt(cw)
    for j, c in enumerate(df.columns):
        cell = gt.cell(0, j); cell.text = str(c)
        cell.fill.solid(); cell.fill.fore_color.rgb = DARK
        for p in cell.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = WHITE
    for i, row in enumerate(df.itertuples(index=False), start=1):
        for j, v in enumerate(row):
            cell = gt.cell(i, j); cell.text = "" if pd.isna(v) else str(v)
            cell.fill.solid(); cell.fill.fore_color.rgb = WHITE if i % 2 else RGBColor(0xF0, 0xF4, 0xFB)
            cell.margin_top = cell.margin_bottom = Pt(2)
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size); r.font.color.rgb = INK
    for i in range(rows):
        gt.rows[i].height = Pt(h / rows)
    return gt


def code(s, sql, l, t, w, h, size=10.5):
    b = box(s, l, t, w, h, fill=RGBColor(0x16, 0x1B, 0x2E), shape=MSO_SHAPE.RECTANGLE)
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Pt(10)
    for i, line in enumerate(sql.strip().split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run(); r.text = line; r.font.name = "Consolas"; r.font.size = Pt(size)
        r.font.color.rgb = RGBColor(0xE6, 0xED, 0xF3)


def new_slide_after(after, title):
    """Copy the template's 'Conclusions' content slide (title + page number only), insert it after `after`."""
    src = slide(45)
    new = prs.slides.add_slide(src.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    # The template's content slides carry a picture background; a solid fill of the same grey avoids copying its image link.
    new.background.fill.solid()
    new.background.fill.fore_color.rgb = RGBColor(0xF2, 0xF4, 0xF8)
    for sh in src.shapes:
        if sh.name.startswith("Title") or (sh.is_placeholder and sh.placeholder_format.type == 13):
            new.shapes._spTree.insert_element_before(copy.deepcopy(sh._element), "p:extLst")
    set_title(new, title)
    ids = prs.slides._sldIdLst
    el = ids[-1]
    ids.remove(el)
    anchor_id = after.slide_id
    for i, sid in enumerate(ids):
        if int(sid.get("id")) == anchor_id:
            ids.insert(i + 1, el)
            break
    return new


# ---------------------------------------------------------------- data for the slides
df = pd.read_csv(ROOT / "data" / "dataset_part_2.csv")
res = pd.read_csv(ROOT / "data" / "model_results.csv").set_index("model")
con = sqlite3.connect(":memory:")
pd.read_csv(ROOT / "data" / "Spacex.csv").to_sql("SPACEXTABLE", con, index=False)
q = lambda sql: pd.read_sql_query(sql, con)

# ---------------------------------------------------------------- 1 title
s = slide(1)
for sh in s.shapes:
    if sh.has_text_frame and "<Name>" in sh.text_frame.text:
        tf = sh.text_frame
        tf.paragraphs[0].runs[0].text = NAME
        for r in tf.paragraphs[0].runs[1:]:
            r.text = ""
        tf.paragraphs[1].runs[0].text = DATE
        for r in tf.paragraphs[1].runs[1:]:
            r.text = ""
        sh.width = Pt(330)

# ---------------------------------------------------------------- 3 executive summary
s = clear(slide(3))
box(s, 61, 120, 405, 30, fill=DARK).text_frame.text = ""
label(s.shapes[-1], "Methodologies", 14, WHITE, True)
text(s, [("Collect:", "SpaceX REST API + Wikipedia scraping (BeautifulSoup)"),
         ("Wrangle:", "landing outcomes → binary label Class"),
         ("Explore:", "10 SQL queries (SQLite) and 7 charts"),
         ("Interact:", "Folium map of sites and proximities; Plotly Dash dashboard"),
         ("Predict:", "logistic regression, SVM, decision tree, KNN tuned with GridSearchCV; checked with 50-fold repeated CV")],
     61, 160, 405, 300, size=14, spacing=8)
box(s, 490, 120, 405, 30, fill=TEAL)
label(s.shapes[-1], "Results", 14, WHITE, True)
text(s, [("66.7%", "of 90 Falcon 9 launches (2010–2020) landed the first stage"),
         ("Learning curve:", "0% before 2013 → 90% in 2019; experience is the strongest signal"),
         ("Orbit & payload:", "SSO, VLEO and heavy (>7 t) payloads land most often; GTO is hardest (52%)"),
         ("Sites:", "KSC LC-39A has the best record; all sites are coastal and far from cities"),
         ("Best model:", "SVM: 83.3% test accuracy, 85.3% ± 8.7% across 50 CV folds; it never misses a landing but over-predicts landings for 3 of 6 failures")],
     490, 160, 405, 300, size=13.5, spacing=7)
link(s, REPO, "All notebooks and code:")

# ---------------------------------------------------------------- 4 introduction
s = clear(slide(4))
text(s, [("Context.", "SpaceX advertises Falcon 9 launches at about $62 million; other providers charge upward of $165 million. "
                      "Most of the saving comes from landing and reusing the first stage."),
         ("Our role.", "As data scientists for a new launch company (\"Space Y\"), we want to bid competitively against SpaceX."),
         ("Why it matters.", "If we can predict whether the first stage will land, we can estimate what a given launch costs SpaceX, "
                             "and therefore how low it can price it.")],
     61, 125, 470, 330, size=16, bullet=False, spacing=14)
callout(s, "1. Which launch attributes (site, orbit, payload, booster, experience) relate to a successful landing?\n"
           "2. How has landing success changed over time?\n"
           "3. Where are launch sites located, and why there?\n"
           "4. Can a classifier predict a landing before launch, and how reliable is it?",
        555, 130, 340, 320, size=14.5, title="Questions we answer")

# extra: data at a glance
s = new_slide_after(slide(4), "The Data at a Glance")
n = len(df)
cards = [(f"{n}", "Falcon 9 launches\nJun 2010 – Nov 2020", DARK), (f"{df.Class.mean():.1%}", "first stages landed\n(Class = 1)", TEAL),
         ("3", "launch sites in the\nmodelling data (4 pads total)", DARK), (f"{df.Orbit.nunique()}", "orbit types", DARK)]
for i, (v, c, col) in enumerate(cards):
    card(s, v, c, 61 + i * 212, 122, 196, 100, col)
image(s, "eda_yearly_trend.png", 61, 236, 520, 235)
callout(s, "Two independent sources (SpaceX API and Wikipedia) were collected and reconciled.\n\n"
           "The live API was down (HTTP 522) when this project ran, so the API notebook falls back to IBM's cached "
           "response and verifies it field-by-field (100% agreement on 5 shared fields) before use.",
        600, 240, 295, 225, size=12, title="Data provenance")

# ---------------------------------------------------------------- 6 methodology overview
s = clear(slide(6))
text(s, [("Data collection:", "SpaceX REST API (requests, json_normalize) and web scraping of Wikipedia (BeautifulSoup)"),
         ("Data wrangling:", "filtered to Falcon 9, imputed missing payload mass, converted 8 landing outcomes into a binary Class label"),
         ("EDA with visualization and SQL:", "matplotlib/seaborn scatter, bar and line charts; 10 SQL queries in SQLite"),
         ("Interactive visual analytics:", "Folium maps (markers, clusters, distance lines) and a Plotly Dash dashboard (dropdown, pie, range slider, scatter)"),
         ("Predictive analysis:", "standardised one-hot features (80 columns), 80/20 split, GridSearchCV (10-fold) for 4 classifiers, "
                                  "accuracy, F1, confusion matrix, repeated stratified CV")],
     61, 130, 830, 350, size=17, spacing=14)

# ---------------------------------------------------------------- 7 data collection overview
s = clear(slide(7))
text(s, ["Two sources were collected independently, then cleaned into one modelling table.",
         ("SpaceX REST API", "(api.spacexdata.com/v4): launch records as JSON; IDs resolved for rocket, launchpad, payload and core"),
         ("Wikipedia", "\"List of Falcon 9 and Falcon Heavy launches\" (fixed revision for reproducibility): HTML tables parsed with BeautifulSoup"),
         ("Course datasets", "(IBM Skills Network) for SQL, Folium and Dash labs")],
     61, 125, 400, 340, size=13.5, spacing=10)
b1 = box(s, 490, 140, 180, 60, fill=DARK); label(b1, "SpaceX REST API\nJSON, 107 launches", 12, WHITE, True)
b2 = box(s, 700, 140, 190, 60, fill=DARK); label(b2, "Wikipedia tables\nHTML, 121 launches", 12, WHITE, True)
arrow(s, 580, 200, 640, 250); arrow(s, 795, 200, 740, 250)
b3 = box(s, 560, 250, 260, 60, fill=LIGHT); label(b3, "Clean, filter, label\nFalcon 9 · single core · ≤ Nov 2020", 12, INK, True)
arrow(s, 690, 310, 690, 345)
b4 = box(s, 560, 345, 260, 60, fill=TEAL); label(b4, "Modelling table\n90 launches × 18 columns", 12, WHITE, True)

# ---------------------------------------------------------------- 8 API
s = clear(slide(8))
text(s, [("Request", "GET /v4/launches/past with requests; if the live API fails, use IBM's cached copy of the same response"),
         ("Normalise", "pd.json_normalize, keep rocket, payloads, launchpad, cores, flight_number, date"),
         ("Resolve IDs", "booster name, payload mass & orbit, site name & coordinates, core block/serial/reuse"),
         ("Validate", "shared fields matched IBM's snapshot 100%"),
         ("Clean", "Falcon 9 only (90 rows); PayloadMass nulls → mean")],
     61, 125, 390, 350, size=12.5, spacing=8)
flow(s, ["GET /v4/launches/past\n(fallback: cached JSON)", "json_normalize → DataFrame", "Keep 1 core · 1 payload · ≤ 2020-11-13",
         "Resolve rocket / launchpad /\npayload / core IDs", "Filter Falcon 9 · impute PayloadMass", "dataset_part_1.csv (90 × 17)"],
     545, 122, 300, step_h=44, gap=13, size=11)
link(s, NB + "01_data_collection_api.ipynb")

# ---------------------------------------------------------------- 9 scraping
s = clear(slide(9))
text(s, [("Request", "the Wikipedia page (revision 1027686922, 9 June 2021) with requests"),
         ("Parse", "BeautifulSoup; find all tables with class \"wikitable plainrowheaders collapsible\" (9 tables)"),
         ("Column names", "from the first table's <th> headers"),
         ("Rows", "each launch row starts with a numeric flight-number <th>; 11 fields extracted per row with helper functions"),
         ("Result", "121 launch rows → spacex_web_scraped.csv")],
     61, 125, 390, 350, size=12.5, spacing=8)
flow(s, ["requests.get(Wikipedia URL)", "BeautifulSoup(html)", "find_all launch tables (9)", "Extract column names from <th>",
         "Parse rows → launch_dict", "DataFrame → CSV (121 rows)"],
     545, 122, 300, step_h=44, gap=13, size=11)
link(s, NB + "02_web_scraping.ipynb")

# ---------------------------------------------------------------- 10 wrangling
s = clear(slide(10))
text(s, [("Explore", "missing values (only LandingPad, 29%: no landing attempted), launches per site and orbit"),
         ("Landing outcome", "= success flag + landing type: True/False/None × ASDS (drone ship), RTLS (ground pad), Ocean"),
         ("Label", "Class = 1 if outcome starts with True, else 0"),
         ("Check", "labels identical to IBM's reference file; success rate 66.7%")],
     61, 125, 400, 230, size=12.5, spacing=8)
counts = df.Outcome.value_counts().rename_axis("Outcome").reset_index(name="Launches")
counts["Class"] = counts.Outcome.str.startswith("True").astype(int)
table(s, counts, 500, 125, 330, 250, size=11)
hflow(s, ["dataset_part_1", "Profile columns", "Map 8 outcomes", "Class 0/1", "dataset_part_2"], 61, 395, 830, h=50, size=11)
link(s, NB + "03_data_wrangling.ipynb")

# ---------------------------------------------------------------- 11 EDA viz
s = clear(slide(11))
charts = pd.DataFrame([
    ["Flight number vs. launch site", "scatter", "does experience at a site raise success?"],
    ["Payload vs. launch site", "scatter", "do sites specialise in payload ranges?"],
    ["Success rate by orbit", "bar", "compare a rate across categories"],
    ["Flight number vs. orbit", "scatter", "is orbit success just experience?"],
    ["Payload vs. orbit", "scatter", "does mass matter differently per orbit?"],
    ["Yearly success trend", "line", "show the change over time"],
    ["Success by booster flight count (extra)", "bar", "does re-flying hurt?"],
], columns=["Chart", "Type", "Why"])
table(s, charts, 61, 125, 830, 270, size=12, col_w=[300, 90, 440])
text(s, ["Scatter plots show two variables and the outcome (colour) together; bars compare rates; a line shows a trend. "
         "The notebook ends by one-hot encoding Orbit, LaunchSite, LandingPad and Serial into 80 numeric features."],
     61, 405, 830, 60, size=12.5, bullet=False)
link(s, NB + "05_eda_visualization.ipynb")

# ---------------------------------------------------------------- 12 EDA SQL
s = clear(slide(12))
text(s, ["Loaded Spacex.csv (101 launches) into SQLite as SPACEXTABLE and ran:",
         "  SELECT DISTINCT: unique launch sites",
         "  LIKE 'CCA%' with LIMIT 5: records from Cape Canaveral sites",
         "  SUM / AVG: total NASA (CRS) payload; average payload of F9 v1.1",
         "  MIN(Date): first successful ground-pad landing",
         "  BETWEEN + AND: drone-ship successes with 4,000–6,000 kg payloads",
         "  CASE + GROUP BY: successful vs. failed missions",
         "  Subquery with MAX: boosters that carried the heaviest payload",
         "  substr(Date): 2015 drone-ship failures by month",
         "  GROUP BY + ORDER BY: rank of landing outcomes, 2010-06-04 to 2017-03-20",
         "  Extra: landing success rate per site"],
     61, 125, 830, 350, size=16, spacing=5)
link(s, NB + "04_eda_sql.ipynb")

# ---------------------------------------------------------------- 13 Folium
s = clear(slide(13))
objs = pd.DataFrame([
    ["Circle + text label", "each launch site (and NASA JSC)", "see where sites are and how they cluster"],
    ["Marker", "each site, with popup", "click for the site name"],
    ["MarkerCluster", "all 56 launches, green / red icons", "compare outcomes per site without clutter"],
    ["MousePosition", "lat/long under the cursor", "read coordinates of nearby features"],
    ["PolyLine + distance label", "site → coast, railway, highway, city", "measure proximity (haversine)"],
], columns=["Map object", "Added for", "Why"])
table(s, objs, 61, 125, 830, 250, size=12, col_w=[190, 290, 350])
text(s, ["Three maps: (1) all sites on a global map, (2) colour-labelled launch outcomes, (3) one site's proximities with distances."],
     61, 395, 830, 50, size=13, bullet=False)
link(s, NB + "06_interactive_map_folium.ipynb")

# ---------------------------------------------------------------- 14 Dash
s = clear(slide(14))
objs = pd.DataFrame([
    ["Dropdown (site-dropdown)", "All Sites or one of 4 sites", "focus the whole dashboard on one site"],
    ["Pie chart", "All: share of successes by site;\none site: success vs. failure", "compare sites, then a site's own record"],
    ["Range slider (payload)", "0–10,000 kg in 1,000 kg steps", "test whether payload range changes success"],
    ["Scatter plot", "payload vs. outcome, colour = booster version", "see which booster/payload combos land"],
], columns=["Component", "Shows", "Why"])
table(s, objs, 61, 125, 830, 240, size=12, col_w=[200, 330, 300])
text(s, ["Two callbacks connect the inputs to the charts: the dropdown drives the pie; the dropdown and slider together drive the scatter. "
         "Booster colours are fixed so they stay comparable as filters change."],
     61, 385, 830, 70, size=13, bullet=False)
link(s, REPO + "/blob/main/dash/spacex_dash_app.py", "GitHub Dash app:")

# ---------------------------------------------------------------- 15 predictive methodology
s = clear(slide(15))
text(s, [("Features:", "80 one-hot / numeric columns, standardised (StandardScaler); target Class"),
         ("Split:", "80% train (72) / 20% test (18), random_state = 2"),
         ("Tune:", "GridSearchCV, 10-fold, for logistic regression (C), SVM (kernel, C, gamma), decision tree (depth, split, leaf), KNN (k, p, algorithm)"),
         ("Evaluate:", "test accuracy, F1, confusion matrix"),
         ("Improve the comparison:", "an 18-launch test set moves 5.6 points per error, so each tuned model is re-scored with 10-fold × 5 repeated stratified CV on all 90 launches (scaler fit inside each fold)"),
         ("Select:", "highest repeated-CV accuracy")],
     61, 122, 420, 355, size=12, spacing=6)
flow(s, ["dataset_part_3 (X) + Class (Y)", "StandardScaler · train/test split", "GridSearchCV × 4 models",
         "Test accuracy · F1 · confusion matrix", "Repeated stratified CV (50 folds)", "Best model: SVM"],
     545, 122, 300, step_h=44, gap=13, size=11)
link(s, NB + "07_predictive_analysis.ipynb")

# ---------------------------------------------------------------- 16 results overview
s = clear(slide(16))
for i, (head, body, col) in enumerate([
        ("Exploratory analysis", "Success rises with experience (flight number, year) and differs by orbit; heavy payloads to VLEO/PO land well.", DARK),
        ("Interactive analytics", "Sites hug the coast near railways and highways; KSC LC-39A has the best record; 2–4 t payloads land most often.", TEAL),
        ("Predictive analysis", "All tuned models reach ~83% on the test set; SVM is the most accurate and most stable across 50 folds.", BLUE)]):
    b = box(s, 61 + i * 283, 140, 265, 50, fill=col); label(b, head, 15, WHITE, True)
    callout(s, body, 61 + i * 283, 198, 265, 220, size=16, fill=LIGHT)

# ---------------------------------------------------------------- 18-23 EDA chart slides
def chart_slide(n, img, points, title=None):
    """Full-width chart, findings underneath in two columns; the last point is the takeaway."""
    s = clear(slide(n), title)
    image(s, img, 61, 118, 834, 262)
    *facts, takeaway = points
    half = (len(facts) + 1) // 2
    text(s, facts[:half], 61, 386, 410, 80, size=12, spacing=4)
    text(s, facts[half:], 485, 386, 410, 50, size=12, spacing=4)
    callout(s, takeaway.replace("Takeaway: ", ""), 485, 436, 410, 38, size=12, title="Takeaway: ")
    return s


early = df.FlightNumber <= 30
chart_slide(18, "eda_flight_vs_site.png", [
    "CCAFS SLC 40 hosts most launches (55), including almost all early ones.",
    f"Early flights (≤30) succeed far less often: CCAFS {df[early & (df.LaunchSite=='CCAFS SLC 40')].Class.mean():.0%} vs. "
    f"{df[~early & (df.LaunchSite=='CCAFS SLC 40')].Class.mean():.0%} later.",
    "VAFB SLC 4E: 1 of 3 early flights landed, 9 of 10 later ones did.",
    "Takeaway: success depends on accumulated experience, not just the site."])
chart_slide(19, "eda_payload_vs_site.png", [
    "VAFB SLC 4E launches no payload above ~9.6 t; the heaviest (>10 t) go from Florida.",
    f"Payloads above 7 t land {df[df.PayloadMass>7000].Class.mean():.0%} of the time vs. {df[df.PayloadMass<=7000].Class.mean():.0%} below.",
    "KSC LC 39A launches a wide range, with most failures below 6 t.",
    "Takeaway: heavy payloads are mostly late-era (Block 5) missions, so mass and experience are tangled."])
chart_slide(20, "eda_success_by_orbit.png", [
    "ES-L1, GEO, HEO and SSO: 100%, but on 1–5 launches each.",
    "VLEO (Starlink) 86% on 14 launches: the most reliable large group.",
    "GTO lowest among large groups: 52% on 27 launches (high-energy orbit, less fuel left to land).",
    "SO: 0% on its single launch.",
    "Takeaway: read rates together with n."], title="Success Rate vs. Orbit Type")
chart_slide(21, "eda_flight_vs_orbit.png", [
    "LEO: success tracks flight number; failures are early.",
    "VLEO appears only after flight 65 and mostly lands.",
    "GTO shows no clear relation to flight number: failures persist through the series.",
    "Takeaway: orbit choice and experience both shape the outcome."])
chart_slide(22, "eda_payload_vs_orbit.png", [
    "Heavy payloads land more often for PO, LEO and ISS missions.",
    "GTO payloads sit between 3 and 7 t, with successes and failures mixed: mass does not separate them.",
    "VLEO payloads cluster near 15.6 t (Starlink batches) and mostly land.",
    "Takeaway: payload mass helps for some orbits only."])
chart_slide(23, "eda_yearly_trend.png", [
    "No landings until 2013, then a steep rise from 2013 to 2017.",
    "Dip in 2018 (61%) as Block 4/5 boosters and new orbits were introduced.",
    "About 90% by 2019 and 84% in 2020.",
    "Takeaway: landing became routine; the most recent launches are the most predictive."])

s = new_slide_after(slide(23), "Extra Insight: Re-flown Boosters Land More Often")
image(s, "eda_success_by_reuse.png", 61, 122, 500, 345)
fl = df.groupby("Flights").Class.agg(["mean", "count"])
blk = df.groupby("Block").Class.agg(["mean", "count"])
text(s, [f"First-flight boosters landed {fl.loc[1,'mean']:.0%} of the time ({int(fl.loc[1,'count'])} launches).",
         f"Every booster on its 2nd flight or later landed ({int(fl.loc[2:].loc[:, 'count'].sum())} launches, 100%).",
         f"Block 5 boosters: {blk.loc[5.0,'mean']:.0%} on {int(blk.loc[5.0,'count'])} launches, vs. {blk.loc[1.0,'mean']:.0%} for Block 1.",
         "Reuse is not a risk factor in this data; it signals a mature, proven booster.",
         "Caveat: survivorship. Only boosters that landed can fly again."],
     585, 128, 310, 345, size=12.5, spacing=8)

# ---------------------------------------------------------------- 24-33 SQL slides
def sql_slide(n, sql, result, explanation, size=12, col_w=None, tbl_h=None):
    s = clear(slide(n))
    lines = sql.strip().count("\n") + 1
    ch = 24 + 16 * lines
    code(s, sql, 61, 122, 834, ch, size=12)
    top = 140 + ch
    if result.shape == (1, 1):  # a single value reads better as a big number
        v = result.iloc[0, 0]
        v = f"{v:,.1f}".replace(".0", "") if isinstance(v, float) else (f"{v:,}" if isinstance(v, (int,)) or str(v).isdigit() else str(v))
        card(s, v, result.columns[0], 61, top, 400, 120, TEAL)
        callout(s, explanation, 485, top, 410, 120, size=14)
        return s
    th = tbl_h or min(24 * (len(result) + 1), 478 - top)
    table(s, result, 61, top, 520, th, size=size, col_w=col_w)
    callout(s, explanation, 600, top, 295, max(min(th, 478 - top), 100), size=13)
    return s


sq = "SELECT DISTINCT Launch_Site FROM SPACEXTABLE;"
sql_slide(24, sq, q(sq), "Four distinct launch pads. CCAFS LC-40 and CCAFS SLC-40 are the same pad (renamed Space Launch Complex 40), "
                         "so there are three physical sites: Cape Canaveral, Kennedy Space Center and Vandenberg.")
sq = "SELECT * FROM SPACEXTABLE WHERE Launch_Site LIKE 'CCA%' LIMIT 5;"
r = q(sq)[["Date", "Booster_Version", "Launch_Site", "PAYLOAD_MASS__KG_", "Orbit", "Customer", "Landing_Outcome"]]
r.columns = ["Date", "Booster", "Site", "Payload kg", "Orbit", "Customer", "Landing"]
s = clear(slide(25))
code(s, sq, 61, 122, 830, 34)
table(s, r, 61, 166, 834, 190, size=11.5)
callout(s, "The first five Cape Canaveral launches (2010–2013) were all F9 v1.0 Dragon missions to LEO/ISS for SpaceX and NASA. "
           "None landed: early attempts used parachutes or were not attempted.", 61, 372, 834, 70, size=14)
sq = "SELECT SUM(PAYLOAD_MASS__KG_) AS total_payload_kg\nFROM SPACEXTABLE WHERE Customer = 'NASA (CRS)';"
sql_slide(26, sq, q(sq), "NASA's Commercial Resupply Services missions carried 45,596 kg to the ISS on Falcon 9 boosters.")
sq = "SELECT AVG(PAYLOAD_MASS__KG_) AS avg_payload_kg\nFROM SPACEXTABLE WHERE Booster_Version = 'F9 v1.1';"
sql_slide(27, sq, q(sq), "F9 v1.1 carried 2,928.4 kg on average, far below Block 5 missions (up to 15,600 kg): early boosters flew lighter payloads.")
sq = "SELECT MIN(Date) AS first_ground_pad_success\nFROM SPACEXTABLE WHERE Landing_Outcome = 'Success (ground pad)';"
sql_slide(28, sq, q(sq), "The first successful ground-pad landing was on 22 December 2015 (ORBCOMM-2, flight 20), five years after the first Falcon 9 launch.")
sq = ("SELECT Booster_Version, PAYLOAD_MASS__KG_ FROM SPACEXTABLE\nWHERE Landing_Outcome = 'Success (drone ship)'\n"
      "  AND PAYLOAD_MASS__KG_ > 4000 AND PAYLOAD_MASS__KG_ < 6000;")
sql_slide(29, sq, q(sq), "Four boosters, all Full Thrust (FT). Two were already on their second flight (B1021.2, B1031.2): reuse was working by 2017.")
sq = ("SELECT CASE WHEN Mission_Outcome LIKE 'Success%' THEN 'Success'\n            ELSE 'Failure' END AS outcome,\n"
      "       COUNT(*) AS missions\nFROM SPACEXTABLE GROUP BY outcome;")
sql_slide(30, sq, q(sq), "100 of 101 missions succeeded (99%); the one failure was CRS-7 in 2015 (in flight). "
                         "Mission success (payload delivered) is near certain; landing the booster is the hard part.")
sq = ("SELECT DISTINCT Booster_Version, PAYLOAD_MASS__KG_ FROM SPACEXTABLE\n"
      "WHERE PAYLOAD_MASS__KG_ = (SELECT MAX(PAYLOAD_MASS__KG_) FROM SPACEXTABLE);")
r = q(sq)
r2 = pd.DataFrame({"Booster": list(r.Booster_Version[:6].str.strip()), "kg": list(r.PAYLOAD_MASS__KG_[:6]),
                   "Booster ": list(r.Booster_Version[6:].str.strip()), "kg ": list(r.PAYLOAD_MASS__KG_[6:])})
sql_slide(31, sq, r2, "12 Block 5 boosters carried the maximum 15,600 kg (Starlink batches). Suffixes like .4 and .7 show these boosters "
                      "were on their 4th–7th flight: heavy missions fly proven boosters.", size=10.5)
sq = ("SELECT substr(Date, 6, 2) AS month, Landing_Outcome, Booster_Version, Launch_Site\nFROM SPACEXTABLE\n"
      "WHERE substr(Date, 1, 4) = '2015' AND Landing_Outcome = 'Failure (drone ship)';")
sql_slide(32, sq, q(sq), "Two drone-ship failures in 2015 (January and April), both F9 v1.1 from CCAFS LC-40: the first attempts to land at sea.")
sq = ("SELECT Landing_Outcome, COUNT(*) AS outcomes FROM SPACEXTABLE\nWHERE Date BETWEEN '2010-06-04' AND '2017-03-20'\n"
      "GROUP BY Landing_Outcome ORDER BY outcomes DESC;")
sql_slide(33, sq, q(sq), "Before March 2017 'No attempt' was the most common outcome (10); drone-ship successes and failures were tied at 5. "
                         "Landing was still experimental in this period.", size=10)

s = new_slide_after(slide(33), "Extra Query: Landing Success Rate by Launch Site")
sq = ("SELECT Launch_Site, COUNT(*) AS launches,\n       SUM(CASE WHEN Landing_Outcome LIKE 'Success%' THEN 1 ELSE 0 END) AS landed,\n"
      "       ROUND(100.0 * SUM(CASE WHEN Landing_Outcome LIKE 'Success%' THEN 1 ELSE 0 END) / COUNT(*), 1) AS landed_pct\n"
      "FROM SPACEXTABLE GROUP BY Launch_Site ORDER BY landed_pct DESC;")
code(s, sq, 61, 122, 830, 92)
table(s, q(sq), 61, 226, 520, 140, size=11)
callout(s, "KSC LC-39A lands 80% of its boosters. CCAFS LC-40 only 23%, because it hosted the early, experimental era; "
           "under its new name SLC-40 the same pad reaches 74%.", 600, 226, 295, 140, size=12.5)

# ---------------------------------------------------------------- 35-37 Folium
s = clear(slide(35), "All Launch Sites on a Global Map")
image(s, "folium_map1_launch_sites.png", 61, 122, 560, 345, border=True)
text(s, ["Three pads on Florida's east coast (Cape Canaveral and Kennedy Space Center, ~7 km apart) and one at Vandenberg, California.",
         "Coastal sites let rockets fly over the ocean and land boosters at sea; failures fall away from people.",
         "Florida (~28.5° N) is close to the equator, so eastward launches gain speed from Earth's rotation.",
         "Vandenberg launches south over the Pacific into polar orbits."],
     640, 128, 255, 345, size=13.5, spacing=10)
s = clear(slide(36), "Colour-Labelled Launch Outcomes per Site")
image(s, "folium_map2_clusters.png", 61, 122, 410, 250, border=True)
image(s, "folium_map2_ksc_outcomes.png", 485, 122, 410, 250, border=True)
geo = pd.read_csv(ROOT / "data" / "spacex_launch_geo.csv").groupby("Launch Site")["class"].agg(["sum", "count"])
text(s, ["Left: MarkerCluster counts per site. Right: KSC LC-39A expanded, 10 green and 3 red markers.",
         "  " + " · ".join(f"{k}: {int(v['sum'])}/{int(v['count'])} landed" for k, v in geo.iterrows()),
         "KSC LC-39A has the best ratio (77%); CCAFS LC-40 has the most launches but only 27% landed (mostly early flights)."],
     61, 382, 834, 95, size=13.5, spacing=4)
s = clear(slide(37), "CCAFS SLC-40 and Its Proximities")
image(s, "folium_map3_proximities.png", 61, 122, 410, 250, border=True)
image(s, "folium_map3_proximities_city.png", 485, 122, 410, 250, border=True)
text(s, ["Distances (haversine) from the pad: highway (Samuel C. Phillips Pkwy) 0.58 km · coastline 0.87 km · railway 1.29 km · Cape Canaveral city 18.3 km.",
         "Sites sit right next to the coast, railway and highway for moving heavy hardware and propellant, but keep a safe buffer from cities in case of failure."],
     61, 382, 834, 95, size=13.5, spacing=6)

# ---------------------------------------------------------------- 39-41 Dash
s = clear(slide(39), "Successful Launches by Site (All Sites)")
image(s, "dash_all_sites.png", 61, 118, 560, 260, border=True)
text(s, ["'All Sites' selected: the pie shows each site's share of all successful landings (24 of 56 launches).",
         "KSC LC-39A contributes the most successes (41.7%), then CCAFS LC-40 (29.2%), VAFB SLC-4E (16.7%) and CCAFS SLC-40 (12.5%)."],
     640, 122, 255, 260, size=13, spacing=10)
callout(s, "Share of successes is not success rate: CCAFS LC-40 launched 26 times but landed only 7. "
           "The next slide looks at one site's own ratio.", 61, 392, 834, 70, size=13.5, title="Read with care: ")
s = clear(slide(40), "KSC LC-39A: the Highest Launch Success Ratio")
image(s, "dash_pie_ksc.png", 61, 118, 560, 260, border=True)
text(s, ["KSC LC-39A selected in the dropdown: 76.9% success (10 of 13 launches), 23.1% failure (3).",
         "The highest success ratio of any site (CCAFS LC-40 27%, VAFB SLC-4E 40%, CCAFS SLC-40 43%)."],
     640, 122, 255, 260, size=13, spacing=10)
callout(s, "LC-39A came into use in 2017, after SpaceX's early learning period, which explains much of its advantage: "
           "the site matters less than when it was used.", 61, 392, 834, 70, size=13.5, title="Why: ")
s = clear(slide(41), "Payload vs. Launch Outcome for All Sites")
image(s, "dash_scatter_0-4000.png", 61, 122, 410, 160, border=True)
image(s, "dash_scatter_4000-10000.png", 485, 122, 410, 160, border=True)
image(s, "dash_scatter_2000-6000.png", 61, 292, 410, 160, border=True)
dash_df = pd.read_csv(ROOT / "data" / "spacex_launch_dash.csv")
pm = dash_df["Payload Mass (kg)"]
bands = [(0, 2000), (2000, 4000), (4000, 6000), (6000, 10001)]
rates = [f"{lo/1000:.0f}–{min(hi,10000)/1000:.0f} t: {dash_df[pm.between(lo, hi, inclusive='left')]['class'].mean():.0%}" for lo, hi in bands]
cat = dash_df.groupby("Booster Version Category")["class"].mean()
text(s, ["Slider set to 0–4 t, 4–10 t and 2–6 t.",
         "Success by payload band: " + " · ".join(rates) + ".",
         f"2–4 t has the highest success rate. Booster FT lands most often ({cat['FT']:.0%}); v1.1 rarely ({cat['v1.1']:.0%}).",
         "Above 6 t there are few launches (9) in this dataset."],
     490, 292, 405, 180, size=12.5, spacing=6)

# ---------------------------------------------------------------- 43-44 ML results
s = clear(slide(43))
image(s, "ml_accuracy.png", 61, 118, 560, 250)
r = res[["cv_accuracy", "test_accuracy", "test_f1", "repeated_cv_mean"]].reset_index()
r.columns = ["Model", "CV accuracy (train)", "Test accuracy", "Test F1", "Repeated-CV accuracy"]
table(s, r, 61, 375, 560, 100, size=11, col_w=[140, 110, 100, 80, 130])
text(s, ["Logistic regression, SVM and KNN tie on the test set at 83.3% (15 of 18 launches).",
         "SVM has the highest cross-validation accuracy (84.8%) and repeated-CV accuracy (85.3%).",
         "Decision tree is weakest (72.2% test)."],
     640, 122, 255, 250, size=13, spacing=10)
callout(s, "SVM (sigmoid kernel, C = 1, gamma = 0.032)", 640, 380, 255, 90, size=13.5, title="Best model\n", fill=LIGHT)
s = clear(slide(44))
image(s, "ml_confusion_matrix.png", 61, 122, 380, 345)
text(s, ["SVM on the 18 test launches: 12 true positives, 3 true negatives, 3 false positives, 0 false negatives.",
         "It never misses a landing (recall 1.00 for 'landed').",
         "Its weakness: 3 of 6 failures were predicted to land (false positives).",
         "For bidding, a false positive means assuming a cheap, reusable launch that turns out expensive: the error to watch."],
     470, 128, 425, 345, size=14.5, spacing=12)

prev = slide(44)
s = new_slide_after(prev, "Extra: Are the Models Really Different?")
image(s, "ml_repeated_cv.png", 61, 122, 540, 280)
text(s, ["Each tuned model re-scored on 50 folds (10-fold × 5 repeats) of all 90 launches, scaler fit inside each fold.",
         f"SVM {res.loc['SVM','repeated_cv_mean']:.1%} ± {res.loc['SVM','repeated_cv_std']:.1%} · KNN {res.loc['KNN','repeated_cv_mean']:.1%} · "
         f"LR {res.loc['Logistic Regression','repeated_cv_mean']:.1%} · Tree {res.loc['Decision Tree','repeated_cv_mean']:.1%}.",
         "The dashed line (66.7%) is a model that always predicts 'lands': every model beats it.",
         "SVM wins with the lowest spread; the three-way test-set tie hid this."],
     620, 128, 275, 345, size=12, spacing=8)
s2 = new_slide_after(s, "Extra: What Drives a Landing?")
image(s2, "ml_feature_importance.png", 61, 122, 480, 345)
text(s2, ["Decision-tree importances agree with the EDA:",
          "FlightNumber (experience) is the top feature.",
          "PayloadMass, GridFins, ReusedCount and Legs follow: the hardware that makes recovery possible.",
          "Orbit GTO and the launch site appear next, matching the orbit and site differences seen in EDA.",
          "Two booster serials (B1017, B1007) also appear: with only 90 launches the tree partly memorises individual boosters, one reason it generalises worst."],
      560, 128, 335, 345, size=12.5, spacing=8)
s3 = new_slide_after(s2, "Business Insight: Using the Model to Bid")
card(s3, "$62M", "SpaceX advertised\nFalcon 9 price", 61, 125, 190, 100, TEAL)
card(s3, "$165M+", "typical price of\nother providers", 266, 125, 190, 100, RED)
card(s3, "85%", "SVM accuracy\n(50-fold mean)", 471, 125, 190, 100, DARK)
card(s3, "12 / 12", "test-set landings the\nmodel predicted correctly", 676, 125, 219, 100, DARK)
text(s3, [("Price signal:", "when the model predicts a landing, expect SpaceX's low reusable price and bid near it; when it predicts no landing "
                            "(heavy GTO, new booster type), SpaceX's cost is higher, which is room for Space Y to compete."),
          ("Risk:", "the model is optimistic (false positives), so treat a predicted landing for GTO missions with caution."),
          ("Next step:", "retrain on post-2020 launches; landing is now near-routine, so the useful question shifts to how many times a booster can be reused.")],
     61, 245, 834, 230, size=13, spacing=10)

# ---------------------------------------------------------------- 45 conclusions
s = clear(slide(45))
text(s, [("Experience drives success.", "Landing went from 0% (2010–2012) to ~90% (2019); flight number is the top model feature."),
         ("Orbit matters.", "SSO, VLEO, PO and ISS missions land often; GTO is hardest (52%)."),
         ("Heavier is not worse.", "Payloads above 7 t landed 88% of the time; they are mostly late-era Block 5 flights."),
         ("Site:", "KSC LC-39A has the best record (77–80%); all sites are coastal, near transport links and far from cities."),
         ("Reuse works:", "every re-flown booster in the data landed."),
         ("Prediction:", "a tuned SVM predicts landings with 83% test accuracy and 85% across 50 CV folds. "
                         "It is good enough to inform launch-cost estimates, but it over-predicts landings for hard missions.")],
     61, 122, 834, 355, size=15.5, spacing=10)

# ---------------------------------------------------------------- 46 appendix
s = clear(slide(46))
text(s, [("Repository:", REPO),
         "  notebooks/: 7 executed notebooks (code + outputs) · src/: their Python sources · dash/: the Dash app",
         "  data/: every dataset used or produced · images/: every chart and screenshot · maps/: interactive Folium HTML",
         ("Data sources:", "SpaceX REST API v4 (IBM cached response, API down on 2026-12-03); Wikipedia revision 1027686922; "
                           "IBM Skills Network course CSVs"),
         ("Tools:", "Python 3.13, pandas, requests, BeautifulSoup, SQLite, matplotlib, seaborn, Folium, Plotly Dash, scikit-learn"),
         ("Reproduce:", "pip install -r requirements.txt, run notebooks 01→07, then python dash/spacex_dash_app.py"),
         ("Model settings:", "SVM kernel=sigmoid, C=1, gamma=0.032 · LR C=1 · KNN k=6, p=1 · Tree gini, depth 10")],
     61, 122, 834, 355, size=13, spacing=8)
for p in s.shapes[-1].text_frame.paragraphs[0].runs[-1:]:
    p.hyperlink.address = REPO

out = ROOT / "presentation" / "capstone.pptx"
prs.save(out)
print("saved", out, len(prs.slides), "slides")
