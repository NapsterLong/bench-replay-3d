"""Online and preview: validate all public download files and links from the training index."""

from shared import O, T, C, launch, sync_playwright, check_default
from pathlib import Path
from hashlib import sha256
from urllib.parse import urljoin
import sys, zipfile


def run(base):
    fallback = urljoin(base, "lower/review.html")
    check = {}
    expected = {}
    for k, c in C.items():
        for ident, m in c["sets"].items():
            check[m["uid"] + ".glb.bin"] = O / "模型" / (m["name"] + ".glb")
            check[m["uid"] + ".csv.bin"] = O / "逐帧数据" / (m["name"] + "_逐帧.csv")
            for r in m["reps"]:
                expected[(k, ident, r["num"])] = str(r["score"])
    with sync_playwright() as driver:
        browser = launch(driver)
        p = browser.new_page(viewport=dict(width=1420, height=956), accept_downloads=True)
        errors = []
        p.on("pageerror", lambda exc: errors.append(str(exc)))
        p.on("response", lambda v: errors.append((v.status, v.url)) if v.status >= 400 else None)
        doc = p.goto(fallback)
        assert doc.ok, (doc.status, p.title())
        p.wait_for_function('()=>document.querySelector("video").readyState>=1')
        p.screenshot(path=T / "home-site.png")
        p.locator("#playOverview").click()
        p.wait_for_function("()=>document.querySelector('video').currentTime>.15")
        p.locator("video").evaluate("v=>v.pause()")
        for rep in p.locator("a.rep").all():
            link = rep.get_attribute("href")
            k = "s" if "squat" in link else "d"
            ident, num = link.split("#")[1].split("-")
            assert expected.pop((k, ident, int(num))) == rep.inner_text().split()[-1]
        assert not expected
        with p.expect_download(timeout=90000) as archive:
            p.locator("#allModels").click()
        with zipfile.ZipFile(archive.value.path()) as z:
            assert len(z.namelist()) == 15 and z.testzip() is None
            for a in check.values():
                if a.suffix == ".glb":
                    assert z.read(a.name) == a.read_bytes()
        print("checked all 15 members of ZIP", flush=True)
        for link in p.locator("a[data-pack]").all():
            name = link.get_attribute("data-pack").split("/")[-1]
            path = check.pop(name)
            print("testing", name, flush=True)
            try:
                with p.expect_download(timeout=10000) as got:
                    link.click(delay=220)
            except Exception:
                print(
                    "test error",
                    p.url,
                    errors,
                    p.locator("#downloadStatus").text_content(timeout=1000),
                    flush=True,
                )
                raise
            assert got.value.suggested_filename == path.name
            assert sha256(got.value.path().read_bytes()).digest() == sha256(path.read_bytes()).digest()
        assert not check
        print("checked every model/CSV and all scores", flush=True)
        p.locator("[data-p=c][data-k=s].focus").click()
        assert p.locator(".rep:visible").count() == 4
        p.locator(".rep:visible").first.click()
        p.wait_for_function('()=>document.querySelector("#busy")?.hidden')
        check_default(p)
        assert p.url.endswith("#c1-5")
        p.click("#export")
        dest = p.locator('#dbody a[href$="review.html"]')
        assert dest.count() == 1 and dest.is_visible()
        with p.expect_popup() as anew:
            dest.click()
        p2 = anew.value
        p2.wait_for_selector("#playOverview")
        p2.set_viewport_size(dict(width=350, height=820))
        p2.locator('a[href="method.html"]').first.click()
        p2.wait_for_selector("table")
        assert "45 个时刻、150 个" in p2.inner_text("main")
        assert p2.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p2.locator('a[href="review.html"]').click()
        p2.wait_for_selector("#playOverview")
        p2.click("button.focus[data-k=d][data-p=z]")
        assert p2.locator(".rep:visible").count() == 27
        p2.locator(".rep:visible").first.click()
        p2.wait_for_function('()=>document.querySelector("#busy")?.hidden')
        check_default(p2)
        assert p2.url.endswith("#z1-1") and "罗马尼亚硬拉" in p2.title()
        assert not errors, errors
        browser.close()
        print("checked overview video, both routes, phone method, cross-links and streams", flush=True)


if __name__ == "__main__":
    run(sys.argv[1].rstrip("/") + "/")
