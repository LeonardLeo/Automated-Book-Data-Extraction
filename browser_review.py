from pathlib import Path
import base64,json,csv,shutil
from catalogue_workbench import build,compare,snapshot
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent;out=ROOT/"results/workbench"
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={"width":1440,"height":1080})
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto((out/"index.html").as_uri())
    def shot(name):
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=str(out/(name+".jpg")),type="jpeg",quality=85,full_page=True)
    assert "1,000 matching books" in page.locator("#count").inner_text()
    assert page.locator(".warn").count()>0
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
    assert "9–16" in page.locator(".pagebar").inner_text()
    page.locator('[data-tab="compare"]').click()
    assert "Identical source files" in page.locator(".notice").inner_text()
    assert "Category composition" in page.locator("#view").inner_text()
    shot("snapshots-desktop")
    page.locator('[data-tab="quality"]').click()
    shot("quality-desktop")
    page.set_viewport_size({"width":390,"height":844})
    page.locator('[data-tab="browse"]').click()
    page.locator("#reset").count() # filters remain collapsed
    assert page.locator("#register tbody tr").count()==5
    shot("catalogue-mobile")
    page.locator("#toggle").click();page.locator("#q").fill("Himalayas")
    assert "1 matching books" in page.locator("#count").inner_text()
    page.locator("#toggle").click()
    shot("filtered-mobile")
    # Exercise a deliberately changed fixture; do not publish it as historical evidence.
    page.set_viewport_size({"width":1440,"height":1080})
    fixture=out/"fixture";fixture.mkdir(exist_ok=True)
    for name in ("index.html","style.css","app.js"):shutil.copy2(out/name,fixture/name)
    report=json.loads((out/"catalogue-data.js").read_text().removeprefix("window.CATALOGUE=").strip().removesuffix(";"))
    a,b=report["snapshots"];b["audit"]["git_blob"]="artificial-test-fixture"
    b["books"][0]["pence"]+=100;b["books"].pop()
    b["books"].append({**b["books"][0],"upc":"fixture-added"})
    report["comparison"]=compare(a,b)
    (fixture/"catalogue-data.js").write_text("window.CATALOGUE="+json.dumps(report)+";")
    page.goto((fixture/"index.html").as_uri())
    page.locator('[data-tab="compare"]').click()
    assert "Different source files" in page.locator(".notice").inner_text()
    page.select_option("#kind","Changed")
    assert page.locator(".comparetable tbody tr").count()==1
    assert "£45.17" in page.locator(".comparetable").inner_text()
    assert "£46.17" in page.locator(".comparetable").inner_text()
    page.select_option("#kind","Added")
    assert "fixture-added" in page.locator(".comparetable").inner_text()
    page.select_option("#kind","Removed")
    assert page.locator(".comparetable tbody tr").count()==1
    page.locator('[data-tab="browse"]').click()
    page.select_option("#cat","Travel")
    with page.expect_download() as dl:page.locator('[data-export="csv"]').click()
    with Path(dl.value.path()).open(encoding="utf-8",newline="") as f:
        assert len(list(csv.DictReader(f)))==11
    shutil.rmtree(fixture)
    assert not errors,errors
    recorded=ROOT/"workbench/catalogue-data.js"
    if recorded.exists():
        saved=json.loads(recorded.read_text().removeprefix("window.CATALOGUE=").strip().removesuffix(";"))
        fresh=json.loads((out/"catalogue-data.js").read_text().removeprefix("window.CATALOGUE=").strip().removesuffix(";"))
        assert saved==fresh,"Recorded offline catalogue differs from validated exports"
        page.goto((ROOT/"workbench/index.html").as_uri())
        assert "1,000 matching books" in page.locator("#count").inner_text()
        assert not errors,errors
        print("RECORDED_DATA_VERIFIED",flush=True)
    browser.close()
for f in sorted(out.glob("*.jpg")):
    raw=base64.b64encode(f.read_bytes()).decode()
    for i in range(0,len(raw),6000):print(f"SHOT_{f.stem}_{i//6000} "+raw[i:i+6000],flush=True)
print("BROWSER_CHECKS_PASSED",flush=True)
