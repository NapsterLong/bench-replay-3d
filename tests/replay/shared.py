from playwright.sync_api import sync_playwright, expect
from pathlib import Path
import os, json, sys

code_root = Path(__file__).resolve().parents[2]
W = Path(os.environ.get("LIFT_WORK", code_root.parent / "数据/运行/深蹲硬拉")).resolve()
T = W / "tests"
T.mkdir(parents=True, exist_ok=True)
D = W / "cache"
O = W / "交付"
C = json.loads((O / "分析索引.json").read_text())
errors = []


def launch(a):
    return a.chromium.launch(
        channel="chrome",
        headless=True,
        args=["--enable-unsafe-swiftshader", "--disable-background-networking"],
    )


def check(p):
    p.wait_for_function(
        "()=>document.querySelector('#busy')?.hidden&&document.title.includes('第 ')", timeout=50000
    )


def sync(p):
    p.wait_for_function(
        """()=>{let v=document.querySelector('#video');return v.readyState>=2&&!v.seeking&&Math.abs(v.currentTime*30-document.querySelector('#seek').value)<.45}""",
        timeout=29000,
    )


def check_overlay(p, enabled=True):
    """Check both camera halves. The checkbox alone cannot detect an empty overlay."""
    assert p.is_checked("#compareBones") == enabled
    assert p.is_visible("#sticks")
    sides = p.locator("#sticks").evaluate("""canvas=>{
        const copy=document.createElement("canvas")
        const w=copy.width=canvas.width, h=copy.height=canvas.height
        const ctx=copy.getContext("2d")
        ctx.drawImage(canvas,0,0)
        const rgba=ctx.getImageData(0,0,w,h).data
        const counts=[0,0]
        for(let i=0;i<w*h;i++){
            if(rgba[4*i+3]>64)counts[i%w<w/2?0:1]++
        }
        return counts
    }""")
    assert (min(sides)>50 if enabled else max(sides)==0), sides


def toggle_overlay(p):
    p.uncheck("#compareBones")
    check_overlay(p, False)
    p.check("#compareBones")
    check_overlay(p)


def check_default(p, hosted=True):
    expected = "compare" if hosted else "model"
    assert p.get_attribute("#stagewrap", "data-mode") == expected
    chosen = p.locator('#mode button[aria-pressed="true"]')
    assert chosen.count() == 1 and chosen.get_attribute("data-mode") == expected
    assert p.locator("#render").is_visible()
    assert p.locator("#filmwrap").is_visible() == hosted
    if hosted:
        sync(p)
        assert p.locator("#video").is_visible() and not p.is_visible("#vidError")
        check_overlay(p)


def capture(p, f):
    p.wait_for_timeout(210)
    p.screenshot(path=T / (f + ".png"), timeout=30000)


def load(b, m, root="", w=1440, h=980, fragment="", mob=False):
    p = b.new_page(viewport=dict(width=w, height=h), has_touch=mob, is_mobile=mob)

    def err(s):
        name = str(s)
        if "GPU stall" not in name and not "favicon" in name:
            print("browser", name[:240])
            errors.append(name[:200])

    p.on("console", lambda q: err(q.text) if q.type in ["warning", "error"] else None)
    p.on("pageerror", err)
    p.set_default_timeout(40000)
    url = (
        root.rstrip("/") + "/" + ("squat.html" if m == "s" else "deadlift.html")
        if root
        else (O / (C[m]["name"] + "_肌群分析.html")).as_uri()
    )
    response = p.goto(url + fragment, wait_until="domcontentloaded", timeout=65000)
    if response and response.status >= 400:
        raise RuntimeError(f"{response.status}: {p.title()}")
    try:
        check(p)
    except Exception:
        capture(p, "error")
        print(p.title(), p.locator("body").inner_text()[:300])
        raise
    assert not p.locator("#nogl").is_visible()
    print(p.title(), p.locator("#score").inner_text(), p.url[-15:], flush=True)
    return p
