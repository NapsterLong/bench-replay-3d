"""Render identified frames with a stable camera and collect synchronized pairs for print."""

import base64, json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

W = Path(os.environ["W"])
O = W / "交付"
tmp = W / "printframes"
tmp.mkdir(exist_ok=True)


def selected(r):
    return r["seek"] if any(q["alert"] for q in r["quality"]) else r["b"]


def capture(browser, cat):
    page = browser.new_page(viewport={"width": 1290, "height": 850})
    page.set_default_timeout(38000)
    page.goto(
        (O / (cat["name"] + "_肌群分析.html")).as_uri(), wait_until="domcontentloaded", timeout=85000
    )
    page.wait_for_function("()=>document.querySelector('#busy').hidden")
    page.click("button[data-mode=compare]")
    page.wait_for_function("()=>document.querySelector('video').readyState>=2")
    # Compare mode triggers on-demand video loading on later group changes.
    page.add_style_tag(
        content="""
  .mast,.liftsbar,.strip,.transport,.note,.library,.record,.readouts,.vtoolbar,.vfoot,aside,#filmwrap{display:none!important}
  .layout,main,#player{display:block!important;padding:0!important;margin:0!important}
  #leaders{opacity:0!important}
  #viewport,#player,#render{width:854px!important;height:480px!important;border-radius:0!important;border:0!important}"""
    )
    for k, m in cat["sets"].items():
        for r in m["reps"]:
            code = m["uid"] + "_" + str(r["num"])
            page.evaluate("(h)=>location.hash=h", k + "-" + str(r["num"]))
            page.wait_for_function(
                """([group,n])=>document.querySelector('#busy').hidden&&
    document.querySelector('[data-person][aria-pressed=true]')?.dataset.person+document.querySelector('#set').value===group&&
    document.querySelector('[data-num][aria-pressed=true]')?.dataset.num==n""",
                arg=[k, r["num"]],
            )
            f = selected(r)
            view = "foot" if r["focus"] == "path" and r["events"] else "close"
            page.locator("#view").evaluate(
                "(el,v)=>{el.value=v;el.dispatchEvent(new Event('change'))}", view
            )
            page.locator("#seek").evaluate(
                "(el,f)=>{el.value=f;el.dispatchEvent(new Event('input'))}", f
            )
            page.wait_for_function(
                """f=>{const v=document.querySelector('#video')
     return v.readyState>=2&&!v.seeking&&Math.abs(v.currentTime*30-f)<.33&&document.querySelector('#filmLoading').hidden}""",
                arg=f,
            )
            assert page.locator("#score").inner_text() == str(r["score"]) and not page.is_visible(
                "#nogl"
            )
            assert page.locator("video").evaluate("v=>Math.round(v.duration*30)") == m["n"]
            if r["events"]:
                assert "alert" in page.locator("#event").get_attribute("class")
            b64 = page.locator("#video").evaluate("""v=>{const c=document.createElement('canvas')
     c.width=810;c.height=Math.round(810*v.videoHeight/v.videoWidth);const cx=c.getContext('2d')
     cx.drawImage(v,0,0,c.width,c.height);return c.toDataURL('image/jpeg',.84).split(',')[1]}""")
            (tmp / (code + "v.jpg")).write_bytes(base64.b64decode(b64))
            page.locator("#render").screenshot(path=tmp / (code + "a.jpg"), type="jpeg", quality=91)
            assert (tmp / (code + "a.jpg")).stat().st_size > 12700
        print(k, cat["name"], len(m["reps"]), "ok", flush=True)
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--enable-unsafe-swiftshader", "--disable-background-networking"],
        )
        allmeta = json.loads((O / "分析索引.json").read_text())
        for k in sys.argv[1:] or ["s", "d"]:
            capture(b, allmeta[k])
        b.close()
