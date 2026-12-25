"""Check the offline landing page, links, keyboard navigation, and four filters."""

from shared import C, O, T, launch, sync_playwright
from pathlib import Path
from urllib.parse import unquote, urlparse
import sys


def run():
    root = (O / "打开训练复盘.html").as_uri()
    with sync_playwright() as driver:
        browser = launch(driver)
        page = browser.new_page(viewport=dict(width=1416, height=992))
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(root)
        page.wait_for_function("()=>document.querySelector('video').readyState>=1")
        assert page.locator("video").evaluate("v=>Math.round(v.duration*30)") == 2062
        page.locator("#playOverview").wait_for()
        page.screenshot(path=T / "overview-desktop.png")
        page.locator("#playOverview").click()
        page.wait_for_function("()=>document.querySelector('video').currentTime>.15")
        page.locator("video").evaluate("v=>v.pause()")
        small = browser.new_page(viewport=dict(width=390, height=898), has_touch=True, is_mobile=True)
        small.goto(root)
        small.locator("#playOverview").wait_for()
        small.screenshot(path=T / "overview-mobile.png")
        small.close()
        expected = {}
        for k, cat in C.items():
            for set_, m in cat["sets"].items():
                for r in m["reps"]:
                    key = cat["name"] + "_肌群分析.html#" + set_ + "-" + str(r["num"])
                    expected[key] = (str(r["score"]), bool(r["events"]))
        links = page.locator("a").evaluate_all(
            """items=>items.map(x=>[x.href,x.classList.contains('rep'),x.lastChild.textContent.trim(),x.classList.contains('alert')])"""
        )
        for url, rep, score, alert in links:
            item = urlparse(url)
            assert item.scheme == "file"
            target = Path(unquote(item.path))
            assert target.exists() and target.is_relative_to(O), target
            if rep:
                assert expected.pop(target.name + "#" + item.fragment) == (score, alert)
        assert not expected
        print(len(links), "links and 117 deep links", flush=True)
        for w in [
            1440,
            1320,
            1270,
            1200,
            1181,
            1180,
            1060,
            924,
            861,
            800,
            768,
            585,
            430,
            390,
            370,
            355,
            320,
        ]:
            page.set_viewport_size(dict(width=w, height=853))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), w
            assert page.evaluate(
                'Array.from(document.querySelectorAll(".rep")).every(x=>x.clientWidth>=40&&x.scrollWidth<=x.clientWidth)'
            ), w
        for k, cat in C.items():
            for p, sub in cat["people"].items():
                page.locator(f'button.focus[data-p="{p}"][data-k="{k}"]').click()
                lead = sub["alerts"][0]
                assert page.locator(".row:visible").count() == lead["groups"]
                assert page.locator(".rep:visible").count() == lead["n"]
                assert page.evaluate('document.activeElement.classList.contains("rep")')
                assert all(
                    x == y
                    for x, y in page.locator(".row:visible").evaluate_all(
                        """rows=>rows.map(row=>[row.querySelector('.subject a').href,row.querySelector('.rep:not([hidden])').href])"""
                    )
                )
                page.locator("#clear").click()
                page.locator('[data-pick="' + p + '"]').click()
                page.locator('[data-pick="' + k + '"]').click()
                assert page.locator(".rep:visible").count() == sub["n"]
                page.locator("#clear").click()
        assert page.locator(".rep:visible").count() == 117
        page.locator("button.focus[data-p=c][data-k=s]").click()
        page.keyboard.press("Enter")
        page.wait_for_function(
            """()=> document.querySelector('#busy')?.hidden&&document.querySelector('[aria-pressed="true"][data-num]')?.dataset.num=='5'""",
            timeout=45000,
        )
        assert page.url.endswith("#c1-5")
        assert page.locator("#score").inner_text() == str(C["s"]["sets"]["c1"]["reps"][4]["score"])
        page.go_back(wait_until="load")
        assert page.locator(".row").count() == 15 and not errors, errors
        browser.close()
        print("mobile, keyboard, movement, athlete and all four trigger filters OK", flush=True)


if __name__ == "__main__":
    run()
