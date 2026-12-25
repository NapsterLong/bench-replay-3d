"""Independent round trip checks for source-to-screen and GLB rig consistency."""

from base import *
from scipy.spatial.transform import Rotation
import subprocess as sp, struct, unicodedata, csv, re
from pypdf import PdfReader
from concurrent.futures import ThreadPoolExecutor
from exporter import sheetcsv


def check_pdf(code_, cat):
    from reportframes import selected

    p = OUT / (cat["name"] + "_逐次复盘.pdf")
    doc = PdfReader(p)
    n = cat["total"]
    assert len(doc.named_destinations) == n + 6
    plain = lambda text: "".join(unicodedata.normalize("NFKC", text).split())
    pages = [plain(page.extract_text()) for page in doc.pages]
    assert len(pages) == (25 if code_ == "s" else 48)
    assert not any(0x2E80 <= ord(k) <= 0x2FFF for k in "".join(pages))
    check = 0
    idx = 1
    for person, profile in cat["people"].items():
        assert doc.get_destination_page_number(doc.named_destinations["/" + person]) == idx
        idx += 2
        for key, set_ in cat["sets"].items():
            if key[0] != person:
                continue
            for j, r in enumerate(set_["reps"]):
                dest = doc.named_destinations["/" + key + "-" + str(r["num"])]
                page = doc.get_destination_page_number(dest)
                assert page == idx + (j // 2)
                assert f"第{r['num']}次{r['score']}分" in pages[page], (
                    code_,
                    key,
                    r["num"],
                    pages[page][:36],
                )
                for msg in (r["cue"], r["long"], r["good"][0]):
                    assert plain(msg) in pages[page], (p, page, msg)
                check += 1
            idx += (len(set_["reps"]) + 1) // 2
    assert check == n
    print(code_, len(pages), "pages", check, "verified", flush=True)


def dump_glb(m):
    data = (OUT / "模型" / (m["name"] + ".glb")).read_bytes()
    assert data[:4] == b"glTF" and struct.unpack_from("<I", data, 8)[0] == len(data)
    length = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20 : 20 + length])
    offset = 28 + length
    n = m["n"]
    nodes = {x["name"]: x for x in doc["nodes"]}

    def unpack(a):
        desc = doc["accessors"][a]
        view = doc["bufferViews"][desc["bufferView"]]
        assert desc["componentType"] == 5126
        dims = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[desc["type"]]
        out = np.frombuffer(
            data,
            np.dtype("<f4"),
            desc["count"] * dims,
            offset + view.get("byteOffset", 0) + desc.get("byteOffset", 0),
        )
        assert np.isfinite(out).all()
        return out.reshape(-1, dims)

    assert len(doc["animations"]) == 1
    anim = doc["animations"][0]
    for a in anim["channels"]:
        tag = a["target"]
        s = anim["samplers"][a["sampler"]]
        node = doc["nodes"][tag["node"]]
        if node.get("extras", {}).get("group") == "muscle":
            continue
        clock = unpack(s["input"])[:, 0]
        arr = unpack(s["output"])
        assert len(clock) == n and np.allclose(clock, np.arange(n) / 30, atol=3.0e-6)
        node[tag["path"]] = arr

    def prop(name, path, default):
        return np.broadcast_to(nodes[name].get(path, default), (n, len(default)))

    def p(name, point=(0.0, 0.0, 0.0)):
        q = prop(name, "rotation", [0.0, 0.0, 0.0, 1.0])
        assert np.max(abs(np.linalg.norm(q, axis=1) - 1)) < 2.0e-6
        scaled = prop(name, "scale", [1, 1, 1]) * point
        return prop(name, "translation", [0.0, 0.0, 0.0]) + Rotation.from_quat(q).apply(scaled)

    rig = load(D / ("rig-" + m["uid"] + ".json"))
    X = np.array(rig["pose"])
    s = np.array(rig["s"])
    delta = []

    def obs(a, b):
        delta.append(norm(a - b))

    for j, side in enumerate(("Left", "Right")):
        for prefix, start, end in [
            ("upper_arm", 0, 2),
            ("forearm", 2, 4),
            ("thigh", 6, 8),
            ("lower_leg", 8, 10),
            ("palm", 4, 12),
        ]:
            tag = side + "_" + prefix
            obs(p(tag), X[:, start + j])
            obs(p(tag, [0.0, 0.0, 1.0]), X[:, end + j])
        obs(p(side + "_hand"), X[:, 12 + j])
        obs(p(side + "_wrist"), X[:, 4 + j])
        h = 1.10 * (-1 if j else 1)
        axis = unit(np.column_stack([np.ones(n), s[:, 3:]]))
        obs(p("Barbell", [h, 0.0, 0.0]), s[:, :3] + h * axis)
    obs(p("Head"), X[:, 14])
    obs(p("Pelvis"), X[:, 6:8].mean(1))
    obs(p("Barbell"), s[:, :3])
    maximum = np.max(delta)
    assert maximum < 3.0e-6, (m["uid"], maximum)
    return float(maximum * 1000)


def film(m):
    k = m["uid"]
    n = m["n"]
    sq = k[0] == "s"
    src = OUT / "视频" / (m["name"] + "_肌群复盘.mp4")
    other = OUT / "资源" / (k + ".mp4")
    stats = k + "-movie.psnr"
    expr = f"[0:v]crop={480 if sq else 576}:384:{1052 if sq else 1004}:154[a];[1:v]scale={480 if sq else 576}:384:flags=lanczos[b];[a][b]psnr=stats_file={stats}"
    sp.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-filter_complex_threads",
            "2",
            "-threads",
            "2",
            "-i",
            src,
            "-threads",
            "2",
            "-i",
            other,
            "-filter_complex",
            expr,
            "-an",
            "-f",
            "null",
            "-",
        ],
        cwd=R,
        check=True,
    )
    rows = (R / stats).read_text().splitlines()
    quality = [float(re.search(r"psnr_avg:(\S+)", r).group(1)) for r in rows]
    assert len(rows) == n and min(quality) > 29
    return round(min(quality), 3), round(float(np.mean(quality)), 3)


def clip(entry):
    m = entry
    i = m["i"]
    k = m["uid"]
    n = m["n"]
    d = load(D / f"motion-{k}.json")
    r = load(D / f"verified-{k}.json")
    assert r["expected"] + r["neutral"] + r["review"] == 8 * n
    assert r["errors"] == 0 and r["warnings"] == 0
    assert all(not rep["events"] or d["flags"][rep["seek"]] for rep in m["reps"])
    for rep in m["reps"]:
        assert rep["lo"] < rep["b"] < rep["hi"]
        assert rep["band"][0] <= rep["score"] <= rep["band"][1]
        assert len(rep["variants"]) == 10 and len(rep["quality"]) == 6
        assert all((q["f"] >= rep["lo"] and q["f"] <= rep["hi"]) for q in rep["quality"])
    with (OUT / "逐帧数据" / (m["name"] + "_逐帧.csv")).open(encoding="utf-8-sig") as f:
        head, *rows = csv.reader(f)
        assert len(rows) == n and all(len(row) == len(head) for row in rows)
    accuracy = dump_glb(m)
    minimum, average = film(m)
    print(k, n, accuracy, minimum, average, flush=True)
    return [
        i,
        k,
        n,
        len(m["reps"]),
        r["errors"],
        r["warnings"],
        r["review"],
        round(accuracy, 6),
        minimum,
        average,
    ]


def main():
    catalog = load(OUT / "分析索引.json")
    sets = sorted([m for a in catalog.values() for m in a["sets"].values()], key=lambda m: m["i"])
    for k, cat in catalog.items():
        check_pdf(k, cat)
    for filename, n in [("117次动作评分与建议.csv", 117), ("702项评分明细.csv", 702)]:
        with (OUT / filename).open(encoding="utf-8-sig") as f:
            head, *rows = csv.reader(f)
            assert len(rows) == n and all(len(r) == len(head) for r in rows)
    with ThreadPoolExecutor(2) as pool:
        out = list(pool.map(clip, sets))
    sheetcsv(
        OUT / "方法/文件验收.csv",
        [
            [
                "编号",
                "代号",
                "模型帧数",
                "重复次数",
                "glTF错误",
                "glTF警告",
                "红色区域采样数",
                "写入最大位置差_mm",
                "实拍区最低PSNR_dB",
                "实拍区平均PSNR_dB",
            ],
            *out,
        ],
    )
    assert sum(a[2] for a in out) == 16305 and sum(a[3] for a in out) == 117
    sp.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            OUT / "十五组肌群速览.mp4",
            "-f",
            "null",
            "-",
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
