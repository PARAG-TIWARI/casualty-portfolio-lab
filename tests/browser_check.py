"""Run Chromium checks against all 77 filter combinations."""

import csv
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with (root / "outputs/portfolio.csv").open() as f:
    rows = list(csv.DictReader(f))

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page = browser.new_page(viewport={"width": 1360, "height": 940})
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    page.goto((root / "dashboard.html").as_uri())
    page.evaluate("document.fonts.ready")
    page.screenshot(path=str(root / "docs/overview.png"), full_page=True)
    page.pdf(
        path=str(root / "docs/Claims-Review.pdf"),
        prefer_css_page_size=True,
        print_background=True,
    )
    page.get_by_role("button", name="Medical malpractice").click()
    assert "25.45 pp" in page.locator("#kpi").inner_text()
    page.click("#inspect")
    page.click("#asof")
    assert page.locator("#grid").inner_text().count("—") == 45
    page.click("#reveal")
    assert "—" not in page.locator("#grid").inner_text()
    page.click("#modelTab")
    page.fill("#rate", "20")
    assert "+20%" in page.locator("#rateLabel").inner_text()
    page.click("#dataTab")
    with page.expect_download() as event:
        page.click("#download")
    assert len(event.value.path().read_text().splitlines()) == 11
    page.click("#reset")
    for line in ["All lines"] + sorted({r["line"] for r in rows}):
        page.select_option("#line", line)
        for year in ["All years"] + sorted({r["year"] for r in rows}):
            page.select_option("#year", year)
            a = [
                r
                for r in rows
                if line in ("All lines", r["line"]) and year in ("All years", r["year"])
            ]
            assert page.locator("#rows tr").count() == len(a)
            expected = (
                100
                * sum(int(r["actual"]) for r in a)
                / sum(int(r["premium"]) for r in a)
            )
            assert (
                abs(float(page.locator(".value").nth(2).text_content()[:-1]) - expected)
                < 0.0051
            )
            assert not any(
                v in page.locator("main").text_content()
                for v in ("NaN", "undefined", "Infinity")
            )
    page.click("#reset")
    for width in [360, 390, 768, 1180, 1440]:
        page.set_viewport_size({"width": width, "height": 900})
        for tab in ["overview", "triangle", "model", "data"]:
            page.click("#" + tab + "Tab")
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), (tab, width)
    assert not errors, errors
    browser.close()
    print("77 filter pairs, 20 viewport checks, reveal, slider and download passed.")
