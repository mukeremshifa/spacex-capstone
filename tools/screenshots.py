"""Capture the Folium maps and the running Dash app as PNGs in images/.

Usage: python tools/screenshots.py maps      (needs maps/*.html from notebook 6)
       python tools/screenshots.py dash      (needs the Dash app running on :8050)
"""
import sys
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMG = ROOT / "images"


def maps(page):
    for name in ["map1_launch_sites", "map3_proximities", "map3_proximities_city"]:
        page.goto((ROOT / "maps" / f"{name}.html").as_uri())
        page.wait_for_timeout(4000)
        page.screenshot(path=str(IMG / f"folium_{name}.png"))
    # Outcomes: show the clusters, then spiderfy KSC LC-39A to show the coloured markers.
    page.goto((ROOT / "maps" / "map2_outcomes.html").as_uri())
    page.wait_for_timeout(4000)
    page.screenshot(path=str(IMG / "folium_map2_clusters.png"))
    page.evaluate("""() => {
        const m = Object.values(window).find(v => v && v instanceof L.Map);
        m.setView([28.5733, -80.6469], 17);
    }""")
    page.wait_for_timeout(3000)
    page.locator(".marker-cluster").first.click()
    page.wait_for_timeout(2500)
    page.screenshot(path=str(IMG / "folium_map2_ksc_outcomes.png"))


def dash(page):
    page.goto("http://127.0.0.1:8050")
    page.wait_for_selector("#success-pie-chart .main-svg")
    page.wait_for_timeout(2000)
    page.screenshot(path=str(IMG / "dash_full_page.png"), full_page=True)

    def top_section(name):
        # Title, dropdown and pie chart together, so the selected site is visible.
        pie = page.locator("#success-pie-chart").bounding_box()
        page.screenshot(path=str(IMG / name), clip={"x": 0, "y": 0, "width": 1400, "height": pie["y"] + pie["height"]})

    top_section("dash_all_sites.png")
    page.click("#site-dropdown")
    page.get_by_role("option", name="KSC LC-39A").click()
    page.mouse.move(5, 5)  # no hover tooltip in the shot
    page.wait_for_timeout(2500)
    top_section("dash_pie_ksc.png")
    page.goto("http://127.0.0.1:8050")
    page.wait_for_selector("#success-payload-scatter-chart .main-svg")
    page.wait_for_timeout(2000)
    handles = page.locator("#payload-slider [role=slider]")
    ranges = {"0-4000": (0, 4), "4000-10000": (4, 10), "2000-6000": (2, 6)}
    for label, (lo, hi) in ranges.items():
        # Reset to the full range, then step each handle with the keyboard (1 step = 1000 kg).
        handles.nth(0).focus(); page.keyboard.press("Home")
        handles.nth(1).focus(); page.keyboard.press("End")
        handles.nth(0).focus()
        for _ in range(lo):
            page.keyboard.press("ArrowRight")
        handles.nth(1).focus()
        for _ in range(10 - hi):
            page.keyboard.press("ArrowLeft")
        page.wait_for_timeout(2500)
        page.locator("#scatter-section").screenshot(path=str(IMG / f"dash_scatter_{label}.png"))


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1400, "height": 850}, device_scale_factor=1.5)
    {"maps": maps, "dash": dash}[sys.argv[1]](page)
    browser.close()
print("done")
