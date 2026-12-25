"""Bench-specific kinematics and visual review cues. All measurements are SI on input.

Variants are the nominal fit, two time offsets and two independent reach offsets.
No ML classifier or EMG calibration is implied. All cutoffs below are display/rubric
choices for this recording, never normative clinical cutoffs.
"""
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import median_filter

# The score is continuous in the metric value between good and poor.
# Signal cutoffs are evaluated on all five fits, separately from scoring.
@dataclass(frozen=True)
class Rule:
    key: str
    label: str
    unit: str
    weight: int
    good: float
    poor: float
    signal: float
    explanation: str


RULES = (
    Rule('drive', '肩肘配合', '%', 25, 5, 28, 15,
         '推起时两侧上臂内收投影与伸肘幅度，相对同组各自中位数的最大不足。任一方向反向按全缺计。'),
    Rule('stack', '底部支撑', '°', 20, 6, 23, 12,
         '最低点前后共 5 帧，肘到握点连线与竖直线夹角的中位数，取较大一侧。不能据此读出腕关节折角。'),
    Rule('land', '落点重复', 'cm', 20, 1, 6, 3,
         '最低点前后 5 帧的杠心前后位置中位数与同组中位数之差，取绝对值。并不要求垂直杠路。'),
    Rule('level', '杠身水平', '°', 15, .8, 3, 2,
         '有效帧的杠身倾角绝对值第 90 百分位。剔除杆端不清楚及遮挡帧，有效覆盖不足 75% 时不计。'),
    Rule('drift', '横向控制', 'cm', 10, 1, 4, 2.4,
         '杠心左右位置的第 95 与第 5 百分位之差。前后弧线不扣分。'),
    Rule('rom', '行程一致', '%', 10, 3, 13, 8,
         '从起始高点到最低点的垂直距离，相对同组中位数的绝对差值比例。不能判断是否触胸。'),
)
LABELS = ('胸大肌', '三角肌前束', '肱三头肌')
SIDES = ('左', '右')
VARIANTS = ('原模型', '同步 −1 帧', '同步 +1 帧', '臂长 −1 cm', '臂长 +1 cm')


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.e-9)


def angle(a, b):
    return np.rad2deg(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))


def kinematics(bar, joints):
    """Arrays are [fit, time, joint, xyz]. Angles are projections in bench axes."""
    shoulder, elbow, grip = np.split(joints, 3, axis=2)
    arm = elbow - shoulder
    fore = grip - elbow
    adduct = np.degrees(np.arctan2(arm[..., 1], np.abs(arm[..., 0])))
    extension = angle(-arm, fore)
    vertical = angle(fore, np.array([0., 1., 0.]))
    tilt = np.degrees(np.arctan2(bar[..., 3], np.hypot(1, bar[..., 4])))
    return adduct, extension, vertical, tilt


def components(poses, lateral=0.):
    """Absolute external-moment components [frames, region, side], N m / kg total.

    Illustrative equal split of gravitational force. In the sensitivity examples,
    add a hypothetical transverse component of opposite sign at the hands.
    Do not solve for individual muscle tension from an external moment.
    """
    s, e, g = np.split(poses, 3, axis=1)
    force = np.array([[-lateral, -1., 0.], [lateral, -1., 0.]]) * (9.80665 / 2)
    ms = np.cross(g - s, force)
    me = np.cross(g - e, force)
    hinge = unit(np.cross(s - e, g - e))
    return np.abs(np.stack([ms[..., 2], ms[..., 0], (me * hinge).sum(-1)], axis=1))


def ramp(value, rule):
    return np.clip((rule.poor - np.asarray(value)) / (rule.poor - rule.good), 0., 1.)


def masks(meta):
    """Flag non-observable sections. An uncertain bar angle need not hide sagittal path."""
    t = meta['t0'] + np.arange(meta['n']) / 30
    hidden = np.zeros(len(t), bool)
    tilt_bad, assistance = hidden.copy(), hidden.copy()
    for start, end, message in meta['warn']:
        frames = (t >= start) & (t <= end)
        tilt_bad |= frames
        if '遮挡' in message or '保护' in message:
            hidden |= frames
        if '保护' in message:
            assistance |= frames
    return hidden, tilt_bad, assistance


def stable_run(active, length=5):
    """Return only contiguous runs at least length frames long."""
    keep = np.zeros(len(active), bool)
    edges = np.diff(np.r_[False, active, False].astype(np.int8))
    for i, j in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
        if j-i >= length:
            keep[i:j] = True
    return keep


def rounded(x, nd=1):
    return np.round(np.asarray(x, float), nd).tolist()


def evaluate(meta, bar, joints, pts):
    """Score each cycle and locate the frames responsible for each cue."""
    if (bar.shape != (5, meta['n'], 5) or joints.shape != (5, meta['n'], 6, 3)
            or not np.isfinite(bar).all() or not np.isfinite(joints).all()):
        raise ValueError('需要原模型和四个扰动模型，且帧数相同、数据完整。')
    limits = np.array(meta['range'])
    L, B, R = limits.T
    if not (np.all(L < B-2) and np.all(B+2 < R) and np.all(L[1:] == R[:-1])
            and L[0] >= 0 and R[-1] < meta['n'] and len(L) >= 3):
        raise ValueError('重复分段缺失或次序错误。')
    hidden, bad_tilt, assist = masks(meta)
    add, ext, fore, tilt = kinematics(bar, joints)
    x, y, z = np.moveaxis(bar[:, :, :3] * 100, -1, 0)
    # Compare the same physical frames for every fit so shifts of a fitted maximum
    # do not cause a discontinuous jump in the score.
    def at(a, positions):
        return np.stack([np.median(a[:, t-2:t+3], axis=1) for t in positions], axis=1)

    gains = np.stack([at(a, R)-at(a, B) for a in (add, ext)], axis=2)
    offsets = at(z, B)
    distances = y[:, L] - y[:, B]
    height_start=y[0,L] - np.median(y[0,L])
    height_low=y[0,B] - np.median(y[0,B])
    fbot = at(fore, B)
    aligned = joints[:,:,4:6] - joints[:,:,2:4]
    horizontal = at(aligned[..., [0,2]]*100, B)
    tilted = at(tilt, B)
    typical = lambda data: np.median(data, axis=1, keepdims=True)
    deficit = np.clip(1 - gains / np.maximum(typical(gains), 1.), 0, 1) * 100
    offset = offsets - typical(offsets)
    rel_dist = (distances / np.maximum(typical(distances), 1.) - 1) * 100
    t = meta['t0'] + np.arange(meta['n']) / 30
    pos90 = np.percentile
    frames = meta['n']
    # 0 = outside the repetition / limited observation; 1 = expected; 2 = review
    state = np.zeros((frames, 3, 2), np.uint8)
    reps = []
    issues = np.zeros(frames, np.uint8)
    tilt_clean = median_filter(tilt, size=(1, 5), mode='nearest')
    baseline_up = np.median((R-B)[:max(2, len(B)//2)]) / 30
    for i, (l,b,r) in enumerate(limits.tolist()):
        ids = np.arange(l,r+1)
        use = ids[~bad_tilt[ids]]
        good = ids[~hidden[ids]]
        warnings = [s for a,c,s in meta['warn'] if t[l] <= c and t[r] >= a]
        aided = bool(assist[ids].any())
        end_hidden = hidden[r-2:r+3].any()
        bot_hidden = hidden[b-2:b+3].any()
        window = ~hidden[ids]
        active = np.arange(l, r+int(i==len(L)-1))
        state[active[~hidden[active]]] = 1
        if not len(good):
            raise ValueError('全程遮挡，无法评估。')
        values = np.stack([
            deficit[:,i].max(axis=(1,2)), fbot[:,i].max(axis=-1), abs(offset[:,i]),
            pos90(abs(tilt[:,use]),90,axis=1) if len(use) else np.zeros(5),
            np.diff(pos90(x[:,good], [5,95],axis=1),axis=0)[0], abs(rel_dist[:,i]),
        ],axis=1)
        valid = np.array([not end_hidden and not bot_hidden and not aided,
                          not bot_hidden, not bot_hidden, len(use)/len(ids)>=.75,
                          len(good)/len(ids)>=.75, not bot_hidden and not hidden[l]])
        if not valid.any():
            raise ValueError('可用指标不足。')
        weights = np.array([rule.weight for rule in RULES]) * valid
        earned = np.column_stack([ramp(values[:,j],rule) for j,rule in enumerate(RULES)])
        scores = np.rint((earned @ weights) * 100 / weights.sum()).astype(int)
        # Activation is never inferred from a score. Cues link movement events to
        # involved regions, bilaterally unless the deviation itself is side-specific.
        metrics = []
        event_log=[]
        for j,rule in enumerate(RULES):
            key = rule.key
            raw = values[:,j]
            flags = raw >= rule.signal
            when = np.zeros(frames, bool)
            focus = b
            loci = []
            if key=='drive':
                when[max(b,r-max(8, (r-b)//3)):r] = True
                focus = max(b, r-4)
                for region,side in np.argwhere((deficit[:,i] >= rule.signal).all(axis=0)):
                    loci.append((0 if region==0 else 2,int(side)))
            elif key=='stack':
                when[max(l,b-9):min(r,b+8)] = True
                loci = [(2,s) for s in range(2) if np.all(fbot[:,i,s]>=rule.signal)]
            elif key=='land':
                when[max(l,b-10):min(r,b+9)] = True
                if np.all(offset[:,i]*np.sign(offset[0,i])>=rule.signal):
                    loci = [(m,s) for m in (0,1) for s in range(2)]
            elif key=='level':
                if len(use):
                    focus = int(use[np.argmax(abs(tilt_clean[0,use]))])
                # A signed, sustained departure in all fits.
                aligned = (tilt_clean[:,ids] * np.sign(tilt_clean[0,ids]) >= rule.signal).all(axis=0)
                when[ids] = stable_run(aligned & ~bad_tilt[ids])
                loci = [(2,0),(2,1)]
            elif key=='drift':
                deviations = x[:,ids] - np.median(x[:,good], axis=1)[:,None]
                focus = int(ids[np.argmax(abs(deviations[0])*window)])
                when[ids] = stable_run((deviations * np.sign(deviations[0]) >= rule.signal/2).all(axis=0) & window)
                loci = [(0,0),(0,1)]
            else:
                when[max(l,b-7):min(r,b+7)] = True
                loci = [(0,0),(0,1)]
            when[:l] = False
            when[r:] = False
            when[hidden] = False
            stable = bool(valid[j] and flags.all() and when.any() and loci)
            if stable:
                for region,side in loci:
                    state[when,region,side] = 2
                issues[when] |= 1 << j
                ii = np.flatnonzero(when)
                if not when[focus]:
                    focus = int(ii[np.argmin(abs(ii-focus))])
                event_log.append(dict(key=key, frame=focus, cells=loci))
            elif valid[j] and flags.any():
                if key == 'stack':
                    loci = [(2,s) for s in range(2) if np.any(fbot[:,i,s]>=rule.signal)]
                if key == 'drive':
                    loci = [(0 if m == 0 else 2,int(s)) for m,s in np.argwhere(
                        (deficit[:,i] >= rule.signal).any(axis=0))]
                if key == 'land':
                    loci = [(m,s) for m in (0,1) for s in range(2)]
                if not when.any():
                    when[max(l,focus-3):min(r,focus+4)] = True
                # Borderline warning: no red attribution if the perturbations disagree.
                for region,side in loci:
                    state[when & (state[:,region,side]==1),region,side] = 0
            metrics.append(dict(key=key, v=rounded(raw[0],2), span=rounded([raw.min(),raw.max()],2),
                                frac=rounded(earned[0,j],4), eligible=bool(valid[j]),
                                alert=stable, borderline=bool(valid[j] and flags.any() and not stable),
                                f=focus))
        # Separate unstable thresholds from genuine occlusion and possible assistance.
        uncertain = any(m['borderline'] for m in metrics)
        status = ('保护待核' if aided else '局部受限' if warnings or not valid.all()
                  else '边界敏感' if uncertain or np.ptp(scores)>=8 else '常规')
        reps.append(dict(num=i+1, lo=l, b=b, hi=r, down=round((b-l)/30,3), up=round((r-b)/30,3),
                         score=int(scores[0]), band=[int(scores.min()),int(scores.max())],
                         variants=scores.tolist(), weight=int(weights.sum()), status=status,
                         warn=warnings, aided=aided, quality=metrics, events=event_log, times=rounded(pts[b],3),
                         span=rounded(distances[0,i]), refspan=rounded(typical(distances)[0,0]),
                         startDelta=rounded(height_start[i]), lowDelta=rounded(height_low[i]),
                         land=rounded(offset[0,i]), depth=rounded(rel_dist[0,i]),
                         stack=rounded(fbot[0,i]), xy=rounded(horizontal[0,i]), botTilt=rounded(tilted[0,i],2),
                         ad=rounded(gains[0,i,0]), ext=rounded(gains[0,i,1]),
                         refad=rounded(typical(gains)[0,0,0]), refext=rounded(typical(gains)[0,0,1]),
                         bottomElbow=rounded(ext[0,b]), baseUp=round(float(baseline_up),3),
                         validTilt=round(len(use)/len(ids)*100), visible=round(len(good)/len(ids)*100)))
    state[hidden] = 0
    # Near extension the elbow flexion plane becomes ill-defined. Do not assign an
    # external elbow moment there. Mask protected frames in every what-if scenario.
    moments = np.stack([components(joints[0], a) for a in (0, -.15, .15)])
    invalid = (ext[0] > 170) | (ext[0] < 10)
    moments[:,:,2,:] = np.where(invalid, -1., moments[:,:,2,:])
    moments[:,hidden] = -1.
    moments[:,:L[0]] = -1.
    moments[:,R[-1]+1:] = -1.
    # Geometric shortening, for the shape only, independent from color and force.
    shape = np.stack([np.clip((add[0]+32)/100,0,1),
                      np.clip((unit(joints[0,:,2:4]-joints[0,:,:2])[:,:,1]+.5)/1.45,0,1),
                      np.clip((ext[0]-50)/110,0,1)],axis=1)
    return reps, dict(state=state, flags=issues, moments=moments, shape=shape, fore=fore[0], tilt=tilt[0],
                      adduct=add[0], extension=ext[0], blocked=hidden, badTilt=bad_tilt)
