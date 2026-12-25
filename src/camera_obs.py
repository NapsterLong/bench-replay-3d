# All image coordinates are on upright 720 x 1280 proxies; Y measured downwards.
# Observations are NOT assumed to have the same image coordinates across sets.
# 'c' is the centre of the sleeve end, N/F refer to near/far side on this camera.
# b: near outer plate centre, f: far inner plate centre. r: silhouette bounding box.
# pt = top of vertical guide, clamp = height clamp, tip = safety arm front lip,
# pin/bolt = two visible adjustment bolts. Point weights account for annotation ambiguity.
from bench_config import value as _param

obs = _param("camera_obs", "obs")
lines = {
    view: {int(axis): segments for axis, segments in axes.items()}
    for view, axes in _param("camera_obs", "lines").items()
}
