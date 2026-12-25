"""Independent RTMPose-X body-only landmarks. Alternate frames are sampled."""

from infer import choose_rois
from base import *
import pose, time
import onnxruntime as ort


def init_body():
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 2
    opt.inter_op_num_threads = 1
    opt.log_severity_level = 3
    cache = W / "mlc2"
    cache.mkdir(exist_ok=True)
    providers = ["CPUExecutionProvider"]
    if "CoreMLExecutionProvider" in ort.get_available_providers():
        providers.insert(
            0,
            (
                "CoreMLExecutionProvider",
                {
                    "ModelFormat": "MLProgram",
                    "MLComputeUnits": "ALL",
                    "RequireStaticInputShapes": "0",
                    "ModelCacheDirectory": str(cache),
                },
            ),
        )
    pose.session = ort.InferenceSession(
        str(Path(os.getenv("BENCH_DATA", C.parent / "数据")) / "模型权重/body7.onnx"),
        opt,
        providers=providers,
    )
    print(
        pose.session.get_inputs()[0].shape,
        pose.session.get_inputs()[0].name,
        pose.session.get_providers(),
    )


def run(i, v):
    dest = D / f"poseX-{key(i, v)}.npz"
    if dest.exists():
        return
    st = time.time()
    cap, ids, r = choose_rois(i, v)
    use = np.arange(0, len(ids), 3)
    ids = ids[use]
    r = r[use]
    r[:, 0] += -6 if v == 1 else 4
    r[:, 2:] *= 1.042
    estimates = []
    for f, q in zip(ids, r):
        estimates.append(pose.pose(cap.get(f), *q))
    p = np.array(estimates)
    assert p.shape[1] == 17
    np.savez(dest, p=p, t=cap.t[ids], ix=ids)
    cap.close()
    print(i, v, len(ids), np.median(p[:, 5:, 2]).round(2), round(time.time() - st, 1), flush=True)


if __name__ == "__main__":
    init_body()
    for i in list(map(int, sys.argv[1:])) or [3, 11, 14, 4, 12, 1, 2, 5, 6, 7, 8, 9, 10, 13, 15]:
        for v in (1, 2):
            run(i, v)
