from shared import *

source = sys.argv[1].rstrip("/") + "/"
bench = W.parent / "肌群分析"
meta = json.loads((bench / "分析索引.json").read_text())
with sync_playwright() as a:
    b = launch(a)
    p = b.new_page(viewport={"width": 1420, "height": 970})
    p.set_default_timeout(45000)
    p.on("pageerror", lambda e: errors.append(str(e)[:210]))
    p.goto(source, wait_until="domcontentloaded", timeout=90000)
    p.wait_for_selector("#busy", state="hidden")
    assert p.locator(".liftsbar a").count() == 3
    assert p.locator(".liftsbar a[aria-current]").inner_text().startswith("卧推")
    assert not p.locator("#nogl").is_visible()
    check_default(p)
    capture(p, "bench-home-" + sys.argv[2])
    toggle_overlay(p)
    p.click('button[data-mode="model"]')
    assert p.is_visible("#render") and not p.is_visible("#filmwrap")
    p.click('button[data-mode="film"]')
    assert p.is_visible("#filmwrap") and not p.is_visible("#render")
    p.reload(wait_until="domcontentloaded")
    p.wait_for_selector("#busy", state="hidden")
    check_default(p)
    counter = 0
    for k, m in meta["sets"].items():
        if p.get_attribute("[data-person][aria-pressed=true]", "data-person") != k[0]:
            p.click("[data-person=" + k[0] + "]")
        if p.input_value("#set") != k[1]:
            p.select_option("#set", k[1])
        p.wait_for_function(
            "name=>document.querySelector('#busy').hidden&&document.title.startsWith(name+' ·')",
            arg=m["name"],
        )
        sync(p)
        assert p.locator("video").evaluate("v=>Math.round(v.duration*30)") == m["n"]
        for r in m["reps"]:
            p.click('[data-num="' + str(r["num"]) + '"]')
            sync(p)
            check_overlay(p)
            assert int(p.input_value("#seek")) == r["b"] and p.inner_text("#score") == str(r["score"])
            p.click("#prevAlert")
            sync(p)
            assert int(p.input_value("#seek")) == r["seek"]
            counter += 1
        print("bench OK", k, counter, flush=True)
    assert counter == 68
    p.click("#classicLink")
    p.wait_for_selector("#group")
    p.wait_for_function("()=>!document.querySelector('#play').disabled")
    p.click("#paths")
    p.click("#newView")
    p.wait_for_selector("#busy", state="hidden")
    p.locator('.liftsbar a[href^="squat"]').click()
    p.wait_for_function("()=>document.title.includes('深蹲')&&document.querySelector('#busy').hidden")
    check_default(p)
    print("All three routes", p.title(), errors)
    assert not errors
    b.close()
