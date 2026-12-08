from pathlib import Path
import base64,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];out=ROOT/"results/workbench"
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={"width":1440,"height":1080})
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto((out/"index.html").as_uri())
    def shot(name):
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=str(out/(name+".jpg")),type="jpeg",quality=85,full_page=True)
    assert "1,000 matching books" in page.locator("#count").inner_text()
    shot("catalogue-desktop")
    page.select_option("#cat","Travel")
    assert "11 matching books" in page.locator("#count").inner_text()
    page.select_option("#sort","price")
    page.locator("[data-book]").first.click()
    assert page.locator("dialog").is_visible();page.locator("dialog button").click()
    with page.expect_download() as dl:page.locator('[data-export="json"]').click()
    assert len(json.loads(Path(dl.value.path()).read_text()))==11
    page.locator("#reset").click();page.locator("#q").fill("unlikely nonexistent title")
    assert "0 matching books" in page.locator("#count").inner_text()
    page.locator("#reset").click();page.locator('[data-page="1"]').click()
    assert "11–20" in page.locator(".pagebar").inner_text()
    page.locator('[data-tab="compare"]').click()
    assert "Identical source files" in page.locator(".notice").inner_text()
    shot("snapshots-desktop")
    page.locator('[data-tab="quality"]').click()
    shot("quality-desktop")
    page.set_viewport_size({"width":390,"height":844})
    page.locator('[data-tab="browse"]').click()
    shot("catalogue-mobile")
    page.locator("#toggle").click();page.locator("#q").fill("Himalayas")
    assert "1 matching books" in page.locator("#count").inner_text()
    page.locator("#toggle").click()
    shot("filtered-mobile")
    assert not errors,errors
    browser.close()
for f in sorted(out.glob("*.jpg")):
    raw=base64.b64encode(f.read_bytes()).decode()
    for i in range(0,len(raw),6000):print(f"SHOT_{f.stem}_{i//6000} "+raw[i:i+6000],flush=True)
print("BROWSER_CHECKS_PASSED",flush=True)
