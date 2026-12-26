from shared import *
from hashlib import sha256
import traceback

root, run = sys.argv[1:3]
base = root.rstrip("/") + "/" if root != "local" else ""


def c(p, s):
    p.locator(s).first.click(timeout=40000)


def settled(p, k):
    p.wait_for_function(
        """([k,n])=>document.querySelector('#busy')?.hidden&&document.querySelector('#set').value==k[1]&&
 document.querySelector('[data-person][aria-pressed=true]').dataset.person===k[0]&&document.title.startsWith(n+' ·')""",
        arg=[k, C[m]["sets"][k]["athlete"]],
    )


def layout(p):
    return p.evaluate(
        """()=>[document.documentElement.scrollWidth,innerWidth,...['.vtoolbar','#mode','.controls','.tabs','.ticker','.scoreline','.topline','.liftsbar'].filter(x=>{const e=document.querySelector(x);return e&&e.scrollWidth>e.clientWidth+3})]"""
    )


def check_sets(b, m, detail=True):
    p = load(b, m, base, 1440, 996)
    assert p.locator('.liftsbar [aria-current="page"]').inner_text().startswith(C[m]["name"])
    check_default(p, hosted=bool(base))
    capture(p, run + m + "home")
    if not base:
        c(p, "button[data-mode=compare]")
        sync(p)
    toggle_overlay(p)
    assert "机位" in p.inner_text("#cam1")
    t = 0
    for k, meta in C[m]["sets"].items():
        if p.get_attribute("[data-person][aria-pressed=true]", "data-person") != k[0]:
            c(p, "[data-person=" + k[0] + "]")
        p.wait_for_function(
            "k=>document.querySelectorAll('#set option').length===k",
            arg=len([a for a in C[m]["sets"] if a[0] == k[0]]),
        )
        if p.input_value("#set") != k[1]:
            p.select_option("#set", k[1])
        settled(p, k)
        sync(p)
        assert p.locator("#video").evaluate("el=>Math.round(el.duration*30)") == meta["n"]
        assert p.locator("[data-num]").count() == len(meta["reps"])
        for r in meta["reps"]:
            c(p, '[data-num="' + str(r["num"]) + '"]')
            sync(p)
            check_overlay(p)
            assert int(p.locator("#seek").input_value()) == r["b"]
            assert p.locator("#score").inner_text() == str(r["score"]), k
            assert r["cue"] in p.locator("#coach").inner_text()
            assert p.url.endswith("#" + k + "-" + str(r["num"]))
            c(p, "#prevAlert")
            sync(p)
            assert int(p.locator("#seek").input_value()) == r["seek"]
            if r["events"]:
                assert "alert" in p.get_attribute("#event", "class"), (
                    k,
                    r["num"],
                    p.inner_text("#event"),
                )
            t += 1
        print("OK", meta["uid"], meta["n"], t, flush=True)
        if k == "c2":
            capture(p, run + m + "overlay")
    assert t == C[m]["total"]
    c(p, "#detail")
    assert p.locator("#dbody .howrow").count() == 6
    c(p, '[data-suggest="2"]')
    assert p.is_visible("#suggest2")
    c(p, '[data-detail="1"]')
    sync(p)
    c(p, "#how")
    assert p.locator("#methodTable .howrow").count() == 6
    c(p, "#close")
    c(p, "[data-tab=map]")
    c(p, '[data-sc="1"]')
    value = p.inner_text("#m00 span")
    c(p, '[data-sc="2"]')
    v = p.inner_text("#m00 span")
    assert value != v or value == "—", (value, v)
    for i in [0, 1, 2, 3]:
        c(p, f'[data-muscle="{i}"]')
        assert p.get_attribute(f'[data-muscle="{i}"]', "aria-pressed") == "true"
        c(p, f'[data-muscle="{i}"]')
    p.locator("#sparkseek").evaluate("e=>{e.value=Number(e.min)+12;e.dispatchEvent(new Event('input'))}")
    sync(p)
    assert p.input_value("#sparkseek") == p.input_value("#seek")
    capture(p, run + m + "curve")
    c(p, "[data-tab=plan]")
    c(p, "#openPlan")
    assert p.locator("#dbody tbody tr").count() == len(C[m]["people"][k[0]]["comparison"])
    c(p, "#returnSummary")
    c(p, "[data-tabperson=z]")
    assert p.locator(".summarygroup [data-link]").count() == C[m]["people"]["z"]["n"]
    c(p, '[data-link="z1-1"]')
    settled(p, "z1")
    sync(p)
    c(p, "button[data-mode=model]")
    if m == "s":
        p.select_option("#set", "3")
        settled(p, "z3")
        c(p, "[data-person=c]")
        settled(p, "c1")
        assert p.locator("#set option").count() == 2
        c(p, "[data-person=z]")
        settled(p, "z1")
    meta = C[m]["sets"]["z1"]
    c(p, "#export")
    capture(p, run + m + "downloads")
    for el, path in [
        ("#downloadModel", O / "模型" / (meta["name"] + ".glb")),
        ("#singleCsv", O / "逐帧数据" / (meta["name"] + "_逐帧.csv")),
        ("#fullScore", O / "117次动作评分与建议.csv"),
        ("#detailCsv", O / "702项评分明细.csv"),
        ("#singleFilm", (W / "站点/lower/films" if base else W / "网页视频") / (meta["uid"] + ".mp4")),
    ]:
        with p.expect_download(timeout=75000) as dl:
            c(p, el)
        assert sha256(dl.value.path().read_bytes()).digest() == sha256(path.read_bytes()).digest(), el
    c(p, "#close")
    for v in ["side", "rear", "foot", "top", "body", "close"]:
        p.select_option("#view", v)
        assert p.input_value("#view") == v
    c(p, "#options")
    for el in ["#trail", "#bones", "#bar", "#muscles", "#rack", "#soften"]:
        c(p, el)
        c(p, el)
    c(p, "#options")
    c(p, "#expand")
    p.keyboard.press("Escape")
    assert not p.locator("#player.wide").count()
    c(p, "#bottom")
    f = int(p.input_value("#seek"))
    c(p, "#next")
    assert int(p.input_value("#seek")) == f + 1
    c(p, "#back")
    assert int(p.input_value("#seek")) == f
    c(p, "#restart")
    p.wait_for_timeout(530)
    c(p, "#play")
    assert 0 < int(p.input_value("#seek")) < 60
    c(p, "#continuous")
    p.wait_for_timeout(600)
    c(p, "#play")
    assert int(p.input_value("#seek")) > 0 and int(p.locator("#seek").get_attribute("min")) == 0
    c(p, "#continuous")
    p.close()
    print("actions OK", m, flush=True)


def small(b, m):
    p = load(b, m, base, 390, 844, "#c2-2", True)
    check_default(p, hosted=bool(base))
    capture(p, run + m + "mobile")
    if not base:
        c(p, "button[data-mode=compare]")
        sync(p)
    toggle_overlay(p)
    capture(p, run + m + "mobilecompare")
    c(p, "button[data-mode=model]")
    for w in [
        320,
        350,
        360,
        370,
        390,
        405,
        420,
        540,
        660,
        673,
        710,
        768,
        820,
        845,
        888,
        950,
        1024,
        1180,
        1280,
    ]:
        p.set_viewport_size({"width": w, "height": 850})
        p.wait_for_timeout(95)
        q = layout(p)
        if q[0] != q[1] or len(q) > 2:
            print("overflow", q, flush=True)
            capture(p, run + m + "overflow" + str(w))
            errors.append([m, w, q])
    if base:
        p.set_viewport_size({"width": 390, "height": 844})
        c(p, '.liftsbar a[href^="./"]')
        p.wait_for_function(
            "()=>document.title.includes('卧推')&&document.querySelector('#busy').hidden"
        )
        assert p.locator("[data-person=c]").get_attribute("aria-pressed") == "true"
        capture(p, run + "benchmobile")
        c(p, '.liftsbar a[href^="squat"]')
        settled(p, "z1")
    p.close()
    print("mobile OK", m, flush=True)


with sync_playwright() as a:
    b = launch(a)
    for m in ["s", "d"]:
        for fn in [check_sets, small] if "basic" not in sys.argv else [small]:
            try:
                fn(b, m)
            except Exception as e:
                traceback.print_exc()
                errors.append([m, fn.__name__, type(e).__name__, str(e)[:120]])
                try:
                    capture(b.contexts[-1].pages[0], run + m + "fail-" + fn.__name__)
                except:
                    pass
    b.close()
print("issues", errors, flush=True)
assert not errors
