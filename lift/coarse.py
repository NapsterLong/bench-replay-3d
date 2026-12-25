import os, time, sys
from base import *
from concurrent.futures import ThreadPoolExecutor
import pose


def initial(i, v, t=0):
    if i < 11:
        if v == 1:
            return [323, 735, 475, 730]
        return [363, 629, 376, 592]
    if v == 1:
        return [300, 775, 705, 1150]
    return [346, 632, 350, 514]


def infer(x, roi, flip=0):
    return pose.pose(x, *roi, flip=flip)


def coarse(pair):
    i, v = pair
    name = D / ("coarse" + key(i, v) + ".npz")
    if name.exists():
        return
    cap = Video(i, v)
    q = initial(i, v)
    start = time.time()
    j = np.arange(0, cap.n, 10)
    poses = []
    for f in j:
        poses.append(infer(cap.get(f), q))
    np.savez(name, ix=j, t=cap.t[j], p=np.array(poses))
    print(
        key(i, v),
        len(j),
        round(time.time() - start, 1),
        np.percentile(np.array(poses)[:, 5:17, 2], [10, 50, 90]).round(2),
        flush=True,
    )
    cap.close()


def init():
    import onnxruntime as ort

    if "CoreMLExecutionProvider" not in ort.get_available_providers():
        pose.init(int(os.environ.get("THREADS", "2")))
        return
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 2
    opt.inter_op_num_threads = 1
    opt.log_severity_level = 3
    cache = W / "mlc"
    cache.mkdir(exist_ok=True)
    pose.session = ort.InferenceSession(
        str(Path(os.getenv("BENCH_DATA", C.parent / "数据")) / "模型权重/end2end.onnx"),
        opt,
        providers=[
            (
                "CoreMLExecutionProvider",
                {
                    "ModelFormat": "MLProgram",
                    "MLComputeUnits": "ALL",
                    "RequireStaticInputShapes": "0",
                    "ModelCacheDirectory": str(cache),
                },
            ),
            "CPUExecutionProvider",
        ],
    )


if __name__ == "__main__":
    init()
    pairs = [
        (i, v)
        for i in (
            [int(x) for x in sys.argv[1:]]
            if len(sys.argv) > 1
            else [3, 11, 1, 2, 12, 5, 14, 6, 10, 15, 4, 7, 8, 9, 13]
        )
        for v in [1, 2]
    ]
    with ThreadPoolExecutor(int(os.environ.get("WORKERS", "1"))) as ex:
        list(ex.map(coarse, pairs))
