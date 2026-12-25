"""Generate auditable Chinese coaching notes from measured movement, not inferred weakness."""
from collections import Counter
from statistics import median
import numpy as np
from muscle_metrics import RULES, SIDES

# All coaching suggestions are conditional. They never diagnose posture or refer to
# load, intent, pain, independence or a cause as known from the fitted skeleton.
TOPICS = {
    'drive': ('肩肘配合', '肘伸展或上臂靠拢的幅度减少，可能与节奏、握距或接近本组极限有关。',
              '轻负荷下分开观察左右伸肘和上臂轨迹，再试完整推起。若多次训练仍在同一侧提前停住，可请专业人员检查肩肘主动活动范围与控制。'),
    'stack': ('底部支撑', '握距、落点和肘路线都能改变这个角度。关节估计偏移也会影响读数。',
              '固定机位和握距，先用轻负荷比较脚端与侧面的肘握关系。若多次无痛练习仍同侧偏离，再评估肩旋转、肘伸展与前臂活动是否左右有别。'),
    'land': ('落点重复', '起始位置、握距或有意改变推法，都可能让落点移动。',
             '用相同机位和较轻负荷练习短暂停顿，记录最低点的前后散布。若多次训练仍向同侧偏移，再由教练观察上背支撑与双肩活动是否对称。'),
    'level': ('杠身水平', '握距标记、起杠位置、左右推起节奏或镜头角度都会影响杠身倾角。',
              '用正对脚端的固定机位复拍，先核对杠片和握距，再观察两端是否总是同侧先升。必要时评估双侧肘伸展和肩带控制。'),
    'drift': ('横向控制', '偏离中线可能来自摆位、双手起始位置或腿部支撑变化，机位移动也会影响估计。',
              '同一机位下比较轻负荷与平时负荷，保持凳面、握距和脚位不变。若轻负荷下仍反复偏向同侧，可请教练检查双脚支撑、躯干稳定与肩带控制。'),
    'rom': ('行程一致', '组内行程变化可能来自起始高度、下放策略或训练目的。模型不能判定触胸。',
            '先确定这组是否打算用同一行程。在无痛、可控的范围内记录起止位置，比较热身和工作组。若轻负荷下也持续受限，再考虑评估肩肘活动度。')
}


def side_hint(rep):
    side = int(np.argmax(rep['stack']))
    dx, dz = rep['xy'][side]
    direction = ('外侧' if dx*(2*side-1)>0 else '内侧') if abs(dx)>=abs(dz) else ('头侧' if dz>0 else '脚侧')
    return SIDES[side], direction, max(abs(dx),abs(dz))


def focus_gain(rep):
    pairs = [(typ, side, a, b) for key,typ in (('ad','上臂靠拢'),('ext','伸肘'))
             for side, (a,b) in enumerate(zip(rep[key], rep['ref'+key]))]
    return min(pairs, key=lambda info: info[2]/max(info[3],1))


def item(rep, metric):
    k, v = metric['key'],metric['v']
    tag, hypothesis, long = TOPICS[k]
    side, pos, offset = side_hint(rep)
    end = '头' if rep['land']>0 else '脚'
    depth = '短' if rep['depth']<0 else '长'
    action, which, gain, ref = focus_gain(rep)
    if k=='stack':
        note=f"底部肘到握点偏离竖直，左 {rep['stack'][0]:.1f}°、右 {rep['stack'][1]:.1f}°。"
        lead=f'{side}侧握点偏向{pos}'
        if offset>=1:
            note+=f'{side}握点在同侧肘的{pos}约 {offset:.1f} cm。'
        face = '侧方' if pos in ('头侧','脚侧') else '脚端'
        cue=(f'从{face}看{side}前臂。下放时微调肘的路线，让握点更接近肘的正上方。'
             '先用轻负荷试，不要在受力时挪动手掌。')
    elif k=='land':
        lead=f'最低点偏向{end}侧'
        note=f"杠心最低时比本组典型位置靠{end}侧 {abs(rep['land']):.1f} cm。"
        if abs(rep['land'])>=8:
            cue=('先安全回架，确认保护措施到位。减轻负荷，从稳定起点重新下放，'
                 '把杠留在胸部上方的可控区域，避开颈面，不在底部横移重杠。')
        else:
            cue='先固定起始位置。选胸部上方一个舒适的参照区，控制最后一段下放，在同一区域换向。'
    elif k=='level':
        lead='两端高度差值得复核'
        note=f"可用帧的杠身倾角第 90 百分位为 {v:.1f}°，有效覆盖 {rep['validTilt']}%。"
        cue='出杠前按刻线核对两手位置，稳定后再下放。推起时让两端一起离开最低点，避免一侧抢先。'
    elif k=='drift':
        lead='杠心左右移动'
        note=f'去掉两端各 5% 的极值后，杠心左右跨度为 {v:.1f} cm。'
        cue='先对齐身体与凳面中线、核对握距。两脚保持稳定支撑，想象双手把整根杠一起向上送。'
    elif k=='rom':
        lead='行程比本组'+depth
        note=f"本次下放 {rep['span']:.1f} cm，本组中位 {rep['refspan']:.1f} cm，相差 {v:.1f}%。"
        if rep['startDelta']<-.5 and rep['depth']<0:
            note+=f"本次起始高点比同组中位低 {abs(rep['startDelta']):.1f} cm。"
        cue='先在相同高度稳住杠，再控制下放到舒适、可重复的位置。不要为了追厘米数强行加深或锁死肘部。'
    else:
        lead=f'{SIDES[which]}侧{action}幅度减小'
        note=f'{SIDES[which]}侧{action}约 {gain:.0f}°，同组同侧中位 {ref:.0f}°，差约 {v:.0f}%。'
        cue='在下放末端稳住躯干。推起时让上臂靠拢和肘部伸展连续衔接，不要为了补行程突然耸肩或猛锁肘。'
    if not metric['eligible']:
        note='可用画面不足，这一项不参与总分。'
    return dict(title=lead, label=tag, evidence=note, cue=cue, cause=hypothesis, long=long)


def praise(rep, key):
    ad, ex = min(rep['ad']), min(rep['ext'])
    values = {q['key']:q['v'] for q in rep['quality']}
    text = {
        'drive':f'推起时两侧上臂都向内靠拢，投影变化至少 {ad:.0f}°，双肘各伸展至少 {ex:.0f}°。',
        'stack':f"底部左右肘握连线与竖直线分别相差 {rep['stack'][0]:.1f}° 和 {rep['stack'][1]:.1f}°，握点比较接近肘上方。",
        'land':f"杠心最低点与本组典型落点相差 {values['land']:.1f} cm，前后位置较稳定。",
        'level':f"可用画面中约九成的杠身倾角不超过 {values['level']:.1f}°，两端高度较接近。",
        'drift':f"杠心左右跨度为 {values['drift']:.1f} cm，横向移动较小。",
        'rom':f"下放行程 {rep['span']:.1f} cm，接近本组中位数 {rep['refspan']:.1f} cm。"
    }
    return text[key]


def review(rep, all_person):
    bits = rep['quality']
    for metric in bits:
        metric.update(item(rep,metric))
    useful=[m for m in bits if m['eligible']]
    winners=sorted(useful,key=lambda m:(-m['frac'],m['key']!='drive'))
    positive = [praise(rep,m['key']) for m in winners[:2] if m['frac']>=.75]
    rep['good']=positive or ['仍可辨认完整下放与推起的运动周期。请结合原片核对各关节和保护情况。']
    # Dominant concerns first. Keep borderline variation separate from robust deviations.
    def cost(metric):
        rule = next(r for r in RULES if r.key==metric['key'])
        return (metric['alert'], (1-metric['frac'])*rule.weight)
    worst=sorted(useful,key=cost,reverse=True)
    if any(m['key']=='land' and m['alert'] for m in useful) and abs(rep['land'])>=8:
        worst.sort(key=lambda m:m['key']!='land')
    selected=worst[0]
    key=selected['key']
    if selected['alert']:
        title=selected['title']
        outlook='优先复核'
    elif selected['borderline']:
        title='再看'+selected['label']
        outlook='边界敏感'
    else:
        title='保持'+selected['label']
        outlook='细节练习'
    if rep['aided']:
        outlook='保护待核'
        title='先确认落点和保护情况'
    rep.update(focus=key,headline=title,outlook=outlook,seek=selected['f'])
    # Only groups with at least one usable value count in the recurrence denominator.
    affected=0
    seen=set()
    total=0
    for group, other in all_person:
        entry=next(m for m in other['quality'] if m['key']==key)
        if not entry['eligible'] or other['aided']:
            continue
        total+=1
        if entry['alert']:
            affected+=1
            seen.add(group)
    scope=f"本批可比较的 {total} 次中，{affected} 次出现{selected['label']}提示，分布在 {len(seen)} 组。"
    if affected==0:
        scope=f"本批可比较的 {total} 次中，没有稳定的{selected['label']}红色提示。"
    rec='多组都出现这一现象，值得跨训练日复测。' if len(seen)>=2 else '目前没有跨组反复出现的证据。'
    rep['recurrence']=scope+rec
    rep['long']=selected['long']
    rep['cause']=selected['cause']
    rep['cue']=selected['cue']
    rep['check']=selected['evidence']
    if rep['aided']:
        rep['good']=[f"可见下放行程为 {rep['span']:.1f} cm，接近组内水平。优先处理落点与保护，不建议照此重复。"]
        rep['check']+='末段有人靠近保护，无法判断是否独立完成。'
    if not selected['alert']:
        rep['check']+=('扰动重算或持续时间不足以支持红色提示。' if selected['borderline']
                       else '这项可作细节练习，未见稳定越线。')
    changed=(rep['up']/rep['baseUp']-1)*100
    tempo=f"本次推起 {rep['up']:.2f} 秒，前半组中位数 {rep['baseUp']:.2f} 秒"
    rep['tempo']=tempo+(f"，耗时增加 {changed:.0f}%。" if changed>=5 else
                        f"，耗时减少 {-changed:.0f}%。" if changed<=-5 else "，两者相近。")
    if changed>=25 and not rep['aided']:
        rep['tempo']+='若目标速度不变，下一组可先充分休息，再比较相同负荷。'
    normal='上臂内收和伸肘方向符合平板卧推的预期，胸大肌、前三角和肱三头肌可共同参与。'
    if rep['aided']:
        text='底部路线明显改变，末段保护情况不清。仅复核轨迹，不判断肌群贡献或独立完成。'
    elif not bits[0]['eligible']:
        text='肩肘关键帧受限，当前无法可靠核对目标动作。'
    elif min(rep['ad']+rep['ext'])<=0:
        text='一侧上臂或肘的净运动方向与预期不符，先核对原片。'
    elif any(m['alert'] for m in bits):
        text='推起具备上臂内收和伸肘。'+selected['label']+'需要复核，不能由此判定某块肌肉代偿。'
    else:
        text=normal
    rep['target']=text


def profile(person):
    """Summarize repeated observations, never promote a set effect to a diagnosis."""
    eligible=[(k,r) for k,r in person if not r['aided']]
    count=Counter(m['key'] for _,r in eligible for m in r['quality'] if m['alert'])
    groups = {}
    for k,r in eligible:
        groups.setdefault(k,[]).append(r)
    rows=[]
    for key,n in count.most_common():
        flagged=[(k,r) for k,r in eligible if any(m['key']==key and m['alert'] for m in r['quality'])]
        n_valid=sum(1 for k,r in eligible if any(m['key']==key and m['eligible'] for m in r['quality']))
        keys=sorted(set(k for k,r in flagged))
        label, cause, plan = TOPICS[key]
        side=''
        if key=='stack':
            by_side=Counter(side_hint(r)[0] for _,r in flagged)
            side=f"角度较大的一侧为左侧 {by_side['左']} 次、右侧 {by_side['右']} 次。"
            if len(by_side)==2:
                side+='两边都出现过，先检查机位和摆位，不据此判断单侧无力。'
        rows.append(dict(label=label, key=key, n=n, total=n_valid, groups=len(keys), direction=side,
                         explain=cause, plan=plan, clips=[[k,r['num']] for k,r in flagged]))
    # A slowdown is a context cue. Do not infer fatigue or penalize slow eccentrics.
    changes=[]
    for key,members in groups.items():
        a=members[-1]
        if a['num']==max(r['num'] for k,r in person if k==key):
            changes.append(round((a['up']/a['baseUp']-1)*100))
    comparison,observations,steps=longitudinal(person,rows)
    return dict(n=len(person), count=len(eligible),comparison=comparison,observations=observations,steps=steps,
                mean=round(float(np.mean([r['score'] for _,r in eligible])),1),
                alerts=rows, slower=sum(x>=25 for x in changes), comparable=len(changes),
                shifts=changes, medianBand=float(median(r['band'][1]-r['band'][0] for k,r in eligible)))


def longitudinal(person,patterns):
    """Describe repeated movement patterns and propose a falsifiable follow-up."""
    comparison=[]
    observations=[]
    for k in sorted({group for group,_ in person}):
        members=[r for g,r in person if g==k]
        safe=[r for r in members if not r['aided']]
        start=members[0]
        comparison.append(dict(
            group=int(k[1]), count=len(safe),
            left=round(median(r['stack'][0] for r in safe),1),
            right=round(median(r['stack'][1] for r in safe),1),
            drift=round(median(r['quality'][4]['v'] for r in safe if r['quality'][4]['eligible']),1),
            start=start['startDelta'],low=start['lowDelta'],
            change=round((members[-1]['up']/start['baseUp']-1)*100) if not members[-1]['aided'] else None))
        for r in members:
            if abs(r['land'])>=8 and r['quality'][2]['alert']:
                observations.append(f"第 {k[1]} 组第 {r['num']} 次最低点相对组内中位数偏向{'头' if r['land']>0 else '脚'}侧约 {abs(r['land']):.1f} cm。")
    early=[g for g in comparison if g['start']<0]
    if len(early)>1:
        diffs=[abs(row['start']) for row in early]
        lo,hi=min(diffs),max(diffs)
        observations.append(f"{len(early)} 组首次下放前的起始高点比各组中位低 {lo:.1f} 至 {hi:.1f} cm。起点受出杠与分段方式影响，行程偏短不一定是下放不够深。")
    focus=patterns[0]['key'] if patterns else 'drive'
    if focus=='stack':
        def group_list(side):
            nums=sorted({k[1] for k,r in person if not r['aided'] and r['quality'][1]['alert'] and side_hint(r)[0]==side})
            return '、'.join(nums)
        left,right=group_list('左'),group_list('右')
        if left and right:
            observations.insert(0,f"第 {right} 组触发底部支撑提示时右侧偏角较大，第 {left} 组则是左侧。拍摄角度与肘点遮挡有变化，优先验证这个换边现象。")
        steps=[
            ('第 1 周　复现摆位','用能轻松控制的重量，固定脚端和侧面两个机位。按杠铃刻线记下握距，出杠后先稳定再下放。留出肩、肘和握点的无遮挡画面。'),
            ('第 2 周　只改变一项','保持握距和负荷，先按原方式推，再试下放末段让肘更接近握点下方。用两路画面对照最低点，避免为了竖直而强夹肘或扩大行程。'),
            ('第 3 周起　分清动作与测量','在相同条件下复拍，比较两次训练底部左右偏角的中位数和换边情况。若复现不稳定，先排除机位和标注差异。若轻负荷下总是同侧受限，请专业人员比较两侧肩旋转、肘伸展和肩带控制。')]
    else:
        worst=max(comparison,key=lambda g:g['drift'])
        best=min(comparison,key=lambda g:g['drift'])
        observations.append(f"杠心左右跨度的组内中位数在第 {worst['group']} 组约 {worst['drift']:.1f} cm，第 {best['group']} 组约 {best['drift']:.1f} cm。先比较摆位和起杠稳定性，不能由横移推断某一侧无力。")
        steps=[
            ('第 1 周　先守住落点','确认合适的保护措施和协助方式。用能轻松控制的重量，先找稳定起点和胸部上方的可控落点。若杠向面颈移动或失控，立即在保护下回架，不继续尝试。'),
            ('第 2 周　比较横移','保持重量、机位和握距，用凳面中线对齐身体，核对左右脚支撑。每次只改一个条件。用脚端录像记录每次杠心左右跨度，比较同组起始段与末段。'),
            ('第 3 周起　检验是否可重复','拆分轻负荷与工作组记录，比较相同条件下的杠心跨度、落点和推起用时。仅末段改变时先看休息、节奏和训练意图。若多日轻负荷下仍持续同向偏移，请专业人员评估双侧上肢活动和躯干控制。')]
    return comparison,observations,steps
