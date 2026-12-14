"""Writes story.json for 'The Shadows Trade Names'.
usage: python projects/shadows-trade-names/make_story.py   (run from the studio folder)"""
import json, os, math

HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, "words.json"), encoding="utf-8"))["words"]
fr = lambda i: round(W[i]["t"] * 30)
shots = []

# ---------------------------------------------------------------- scenes
BLUE_SKY = {"top": "#4f86d8", "horizon": "#b4d2f4", "gradientHeight": 0.5, "haze": "#e2edf9", "hazeHeight": 0.06, "cloudLight": "#ffffff", "cloudDark": "#aebcd8", "cloudCover": 0.36, "cloudScale": 1.3, "cloudSeed": 5}
FOG = {"sky": BLUE_SKY, "fog": {"color": "#cfdcf2", "density": 0.0026},
       "lights": {"hemi": {"sky": "#dfe6ff", "ground": "#9a948c", "intensity": 0.95}, "key": {"color": "#fff0d8", "intensity": 3.2, "from": [0.55, 0.62, 0.6], "shadow": True}}}
DUSK = {"sky": {"top": "#7f5f96", "horizon": "#e8a0a0", "gradientHeight": 0.55, "haze": "#eab0a8", "hazeHeight": 0.06, "cloudLight": "#f6c8c0", "cloudDark": "#8f6488", "cloudCover": 0.5, "cloudScale": 1.2, "cloudSeed": 4},
        "lights": {"hemi": {"sky": "#c79ab4", "ground": "#4a2a30", "intensity": 1.0}, "key": {"color": "#ffc4a4", "intensity": 2.2, "from": [0.4, 0.5, 0.8], "shadow": True}}}
NIGHT_POST = {"toneMapping": "none", "exposure": 1, "bloom": {"strength": 0.36, "radius": 0.8, "threshold": 0.92}, "ao": {"radius": 1.5, "intensity": 1}, "grade": {"saturation": 1.05, "contrast": 1.0, "lift": [0, 0, 0], "gain": [1.05, 0.97, 0.9], "gamma": 1, "vignette": 0}}
NIGHT_L = {"post": NIGHT_POST, "lights": {"hemi": {"sky": "#a87a70", "ground": "#42241c", "intensity": 1.9}, "key": {"color": "#ffe8dc", "intensity": 3.1, "from": [0.35, 0.6, 0.8], "shadow": True}}}
DARK_L = {"post": NIGHT_POST, "lights": {"hemi": {"sky": "#4a3a4a", "ground": "#1c1420", "intensity": 1.1}, "key": {"color": "#b0a0c0", "intensity": 1.6, "from": [0.3, 0.6, 0.8], "shadow": True}}}
KITCH_L = {"lights": {"hemi": {"sky": "#e6ddd2", "ground": "#8a7a6a", "intensity": 1.55}, "key": {"color": "#ffe6c0", "intensity": 2.5, "from": [-0.55, 0.6, 0.6], "shadow": True}}}
SCENES = {
    "street":  dict(set="fireStreet", setParams={"bowls": None}, look="DAY_SUN", lookOverrides=FOG, shadow={"focus": [0, 0, -8], "extent": 44}),
    "dusk":    dict(set="fireStreet", setParams={"houses": {"lit": 0.5}}, look="DUSK_MAGENTA", lookOverrides=DUSK, shadow={"focus": [0, 0, -8], "extent": 44}),
    "night":   dict(set="fireStreet", setParams={"houses": {"lit": 0.75}, "flames": False}, look="NIGHT_EMBER", lookOverrides=NIGHT_L, shadow={"focus": [0, 0, -8], "extent": 44}),
    "dark":    dict(set="fireStreet", setParams={"houses": {"lit": 0.0}, "flames": False}, look="NIGHT_EMBER", lookOverrides=DARK_L, shadow={"focus": [0, 0, -8], "extent": 44}),
    "plaza":   dict(set="tabletPlaza", look="DAY_COOL", lookOverrides={"sky": BLUE_SKY, "lights": {"hemi": {"sky": "#dfe6ff", "ground": "#9a948c", "intensity": 1.0}, "key": {"color": "#fff0d8", "intensity": 2.8, "from": [0.5, 0.62, 0.62], "shadow": True}}}, shadow={"focus": [0, 0, -4], "extent": 30}),
    "plazaN":  dict(set="tabletPlaza", look="NIGHT_EMBER", lookOverrides=NIGHT_L, shadow={"focus": [0, 0, -4], "extent": 30}),
    "kitchen": dict(set="kitchen", setParams={"chairs": [], "table": None}, look="INTERIOR_NEUTRAL", lookOverrides=KITCH_L, shadow={"focus": [-4, 3, -3], "extent": 26}),
    "field":   dict(set="nightField", setParams={"houses": {"lit": 0.5}, "ground": {"dark": "#3a3024", "light": "#6a5a3c"}}, look="NIGHT_EMBER", lookOverrides=NIGHT_L, shadow={"focus": [0, 0, -18], "extent": 70}),
    "court":   dict(set="fireCourtyard", setParams={}, look="NIGHT_EMBER", lookOverrides=NIGHT_L, shadow={"focus": [0, 0, -8], "extent": 50}),
}

# ---------------------------------------------------------------- helpers
def A(ch, x, z, yaw=0, face="neutralTalk", faces=(), clips=(), **kw):
    a = {"character": ch, "pos": [x, z], **({} if yaw is None else {"yaw": yaw}), "faces": [{"f": 0, "v": face}] + [{"word": w, "v": v} for w, v in faces]}
    if clips: a["clips"] = [({"clip": c, "word": w} if isinstance(w, int) and w >= 0 else {"clip": c, "at": -w - 1000}) for c, w in clips]
    a.update(kw); return a
TALKERS = {"neutralTalk", "bigHappy", "smug", "angryTalk", "dotSmile", "worried", "deadpan", "happyArcs", "angryFrown", "nervous", "laugh", "eyesClosedTalk"}
PAIR = {"neutralTalk": "eyesClosedTalk", "bigHappy": "laugh", "laugh": "bigHappy", "worried": "nervous", "nervous": "worried", "blank": "worried", "deadpan": "blank", "smug": "happyArcs",
        "dotSmile": "happyArcs", "happyArcs": "dotSmile", "angryFrown": "angryTalk", "angryTalk": "angryFrown", "hollowShock": "blank", "scream": "hollowShock", "grittedAngry": "angryTalk", "disgust": "deadpan"}
HELD = lambda clip: (clip, -990)

def cam(target, frm, push=0.2, whip=None, out=None, shake=None, fov=47, rise=0, pan=None, to=None):
    t = list(target); p0 = list(frm)
    near = math.dist(p0, t) < 9.5
    p1 = list(to) if to else [p0[i] + (t[i] - p0[i]) * (min(push, 0.05) if near else push * 1.3) for i in range(3)]; p1[1] += rise
    if not to: p1[0] += 0.9 * (1 if p0[0] >= t[0] else -1) * (-1 if len(shots) % 2 else 1)
    keys = []
    if whip: keys += [{"f": -1, "pos": p0, "target": [t[0] + whip, t[1], t[2]]}, {"f": 4, "pos": p0, "target": t, "ease": "easeOutCubic"}]
    else: keys += [{"u": 0, "pos": p0, "target": t}]
    t1 = pan if pan else t
    if out:
        keys += [{"u": 0.9, "pos": p1, "target": t1, "ease": "linear"}, {"u": 1.07, "pos": p1, "target": [t1[0] + out, t1[1], t1[2]], "ease": "easeInQuart"}]
    else: keys += [{"u": 1, "pos": p1, "target": t1, "ease": "linear"}]
    c = {"fov": fov, "keys": keys}
    if shake: c["shake"] = shake
    return c
def med(x, z, side=3.0, dist=11.5, h=4.4, ty=3.9, **kw): return cam([x, ty, z], [x + side, h, z + dist], **kw)
def close(x, z, side=1.6, dist=8.0, h=4.8, ty=4.7, **kw): return cam([x, ty, z], [x + side, h, z + dist], **kw)
def wide(x, z, side=7, dist=30, h=8, ty=5, **kw): return cam([x, ty, z], [x + side, h, z + dist], **kw)
def track(target, frm, delta, push=0.0, shake=None):
    t1 = [target[i] + delta[i] for i in range(3)]; p1 = [frm[i] + delta[i] + (t1[i] - frm[i] - delta[i]) * push for i in range(3)]
    c = {"fov": 47, "keys": [{"u": 0, "pos": list(frm), "target": list(target)}, {"u": 1, "pos": p1, "target": t1, "ease": "linear"}]}
    if shake: c["shake"] = shake
    return c
IMPACT = lambda f=0: [{"f0": f, "f1": f + 10, "ampDeg": [0.5, 0.5], "mode": "alt", "decay": 0.75}]
RUMBLE = lambda f=0, n=50: [{"f0": f, "f1": f + n, "ampDeg": [0.04, 0.5], "mode": "alt", "bursts": 2}]
def props(*items): return {"type": "props", "items": [dict(i) for i in items]}
def crowd(area, n, pal="water", facing=0, cheer=0.0, seed=1, **kw): return {"palette": pal, "count": n, "area": list(area), "facing": facing, "cheer": cheer, "seed": seed, **kw}
def TOWN(seed=1, cheer=0.0, z0=-70, z1=-14, mood="calm", walk=0.4, run=False):
    w = dict(mood=mood, walk=walk, walkDir=0, bothWays=True, run=run)
    return [crowd([-8, z0, 12, z1], 30, "water", 0, cheer, seed, **w), crowd([-8, z0, 12, z1], 22, "fire", 0, cheer, seed + 7, **w),
            crowd([-8, z0 - 60, 14, z0 - 4], 20, "water", 0, cheer, seed + 3, **w)]

# props that carry the story
def LAMP(x, z, glow=0.8):
    return [dict(shape="cyl", pos=[x, 4, z], size=[0.18, 8], color="#2a2a30"),
            dict(shape="box", pos=[x, 8.2, z], size=[0.8, 1.0, 0.8], color="#ffd060", glow=glow),
            dict(shape="box", pos=[x, 7.6, z], size=[1.0, 0.25, 1.0], color="#3a3a40")]
def LANTERN(x, y, z, glow=0.9):
    return [dict(shape="box", pos=[x, y, z], size=[0.55, 0.7, 0.55], color="#ffd060", glow=glow)]
def PORCHLAMP(x, y, z):
    return [dict(shape="box", pos=[x, y, z], size=[0.45, 0.6, 0.45], color="#ffe08a", glow=0.9)]
def BED(x, z):
    return [dict(shape="box", pos=[x, 1.0, z], size=[5.5, 0.7, 8.5], color="#7a5a3c"),
            dict(shape="box", pos=[x, 1.55, z], size=[5.2, 0.5, 8.2], color="#e8e2d2"),
            dict(shape="box", pos=[x, 1.9, z - 3.2], size=[3.6, 0.5, 1.6], color="#f4f0e6")]
def BREAD(x, y, z):
    return [dict(shape="box", pos=[x, y, z], size=[0.9, 0.4, 0.6], color="#c98a4a"),
            dict(shape="box", pos=[x + 1.0, y, z + 0.2], size=[0.9, 0.4, 0.6], color="#b87a3a")]
def PHONE(x, y, z, glow=0.9):
    return [dict(shape="box", pos=[x, y, z], size=[0.35, 0.6, 0.08], color="#bfe4ff", glow=glow)]
def ROPE(x, z):
    return [dict(shape="box", pos=[x, 0.35, z], size=[2.6, 0.12, 0.12], color="#c8a878"),
            dict(shape="box", pos=[x, 2.2, z], size=[2.6, 0.12, 0.12], color="#c8a878")]
def OVEN(x, z):
    return [dict(shape="box", pos=[x, 1.6, z], size=[3.0, 3.2, 2.0], color="#4a4a50"),
            dict(shape="box", pos=[x, 2.0, z + 1.05], size=[2.0, 1.2, 0.1], color="#ff9a3a", glow=0.9)]
def CARRIAGE(x, z):
    return [dict(shape="box", pos=[x, 1.3, z], size=[2.2, 1.4, 3.0], color="#d8d2e0"),
            dict(shape="cyl", pos=[x - 0.9, 0.55, z + 1.1], size=[0.55, 0.35], color="#2a2a30", rotX=90),
            dict(shape="cyl", pos=[x + 0.9, 0.55, z + 1.1], size=[0.55, 0.35], color="#2a2a30", rotX=90)]

def stall(x, z, cloth="#b85a3a", trim="#e8d8b8"):
    return [dict(shape="box", pos=[x, 1.0, z], size=[2.6, 0.25, 1.6], color="#8a6a48"),
            dict(shape="box", pos=[x, 1.25, z], size=[0.5, 0.35, 0.5], color="#d8a24a"),
            dict(shape="box", pos=[x + 0.7, 1.2, z + 0.25], size=[0.45, 0.3, 0.45], color="#c07a3a"),
            dict(shape="box", pos=[x - 0.7, 1.2, z - 0.2], size=[0.45, 0.3, 0.45], color="#e0c070"),
            dict(shape="box", pos=[x, 2.9, z - 0.5], size=[3.0, 0.35, 2.2], color=cloth, rotX=-8),
            dict(shape="box", pos=[x, 2.75, z + 0.6], size=[3.1, 0.18, 0.4], color=trim),
            dict(shape="cyl", pos=[x - 1.3, 1.7, z - 0.7], size=[0.1, 3.4], color="#6a5a46"),
            dict(shape="cyl", pos=[x + 1.3, 1.7, z - 0.7], size=[0.1, 3.4], color="#6a5a46")]
def barrel(x, z, color="#6a4a32"):
    return [dict(shape="cyl", pos=[x, 0.6, z], size=[0.32, 1.2], color=color),
            dict(shape="cyl", pos=[x, 0.35, z], size=[0.35, 0.12], color="#3a3028"),
            dict(shape="cyl", pos=[x, 0.9, z], size=[0.35, 0.12], color="#3a3028")]
def banner(x, y, z, color="#b03a4a"):
    return [dict(shape="box", pos=[x, y, z], size=[1.1, 1.8, 0.06], color=color),
            dict(shape="cyl", pos=[x, y + 1.0, z], size=[0.06, 2.4], color="#3a3038", rotZ=90)]
STREET_DRESS = stall(-7.6, -23) + stall(9.4, -29, "#4a6a8a", "#d8d8e8") + \
    barrel(-8.6, -5) + barrel(-8.6, -6.4) + barrel(10.2, -9) + \
    banner(-6.2, 6.4, -31) + banner(11.0, 6.0, -27, "#3a6a4a")
PLAZA_DRESS = stall(-8.8, -11, "#6a3a6a", "#e8d0e8") + stall(9.6, -9, "#8a5a3a", "#f0e0c0") + \
    barrel(-9.4, -3) + barrel(10.4, -4.8) + banner(-7.4, 7.2, -14, "#b03a4a") + banner(9.8, 7.0, -13, "#3a4a8a")
DRESS = {"street": STREET_DRESS, "dusk": STREET_DRESS, "night": STREET_DRESS, "dark": STREET_DRESS,
         "plaza": PLAZA_DRESS, "plazaN": PLAZA_DRESS}

CUE = [0]
def S(id, cue, scene, actors, camera, vfx=(), crowds=(), sound=None, **over):
    dress = over.pop("dress", True)
    if scene in DRESS and dress:
        vfx = list(vfx) + [props(*DRESS[scene])]
    for i, a in enumerate(actors):
        if a.get('talk') is False:
            del a['talk']          # leave it unspoken; do not auto-mouth this actor
            continue
        elif 'talk' not in a and i == 0 and a['faces'][0]['v'] in TALKERS:
            a['talk'] = True       # the first actor mouths the narrator's words
    s = {"id": f"{len(shots) + 1:02d}_{id}", "cue": cue, **json.loads(json.dumps(SCENES[scene])), "actors": actors, "camera": camera}
    if vfx: s["vfx"] = list(vfx)
    if crowds: s["crowds"] = list(crowds)
    if sound: s["sound"] = sound
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(s.get(k), dict): s[k] = {**s[k], **v}
        else: s[k] = v
    sfx = list(MANUAL_SFX.get(cue, []))
    sfx = [x for x in sfx if os.path.exists(os.path.join(HERE, "..", "..", "sfx", x["type"] + ".wav"))]
    if sfx: s["sfx"] = sfx
    shots.append(s)
MANUAL_SFX = {
    0: [{"type": "whoosh_air", "at": 0, "gain": -3}],
    42: [{"type": "pop_b", "at": 0}],
    76: [{"type": "bell_pop", "at": 0, "gain": -4}],
    178: [{"type": "crowd_cheer", "at": 0, "dur": "shot", "gain": 1}],
    183: [{"type": "click", "at": 2, "gain": 0}],
    193: [{"type": "clock_tick", "at": 0, "dur": "shot", "gain": -6}],
    201: [{"type": "thunder", "at": 0, "gain": 2}],
    207: [{"type": "crowd_panic", "at": 0, "dur": "shot", "gain": -2}],
    236: [{"type": "crowd_panic", "at": 0, "dur": "shot", "gain": -1}],
    243: [{"type": "crowd_panic", "at": 0, "dur": "shot", "gain": -4}],
    323: [{"type": "bell_pop", "at": 0, "gain": -2}],
    372: [{"type": "crowd_cheer", "at": 0, "dur": "shot", "gain": 2}],
    419: [{"type": "pop_c", "at": 0, "gain": -3}],
}
def at(cue=None):
    c = SENT[_ci[0]]; _ci[0] += 1; CUE[0] = c
    return c
SENT = [0, 9, 18, 24, 34, 42, 56, 61, 68, 76, 81, 86, 90, 94, 104, 115, 120, 125, 137, 142, 147, 152, 154, 159, 164, 171, 175, 178, 183, 193, 201, 202, 207, 212, 217, 223, 226, 233, 236, 243, 248, 250, 252, 258, 264, 270, 274, 279, 283, 291, 303, 313, 320, 323, 328, 331, 342, 346, 347, 357, 362, 366, 372, 375, 382, 385, 388, 394, 403, 411, 419, 425]
_ci = [0]

# ---------------------------------------------------------------- generic explainer (auto)
import re as _re

_script = open(os.path.join(HERE, "script.txt"), encoding="utf-8").read().strip()
_tokens = _script.split()
_starts = []
_n = 0
for _sent in _re.findall(r"[^.?!]+[.?!]*", _script):
    _w = _sent.split()
    if not _w:
        continue
    if _n > 0:
        _starts.append(_n)
    _n += len(_w)
_starts = sorted(set([0] + [s for s in _starts if 0 <= s < len(_tokens)]))

MAX_SHOTS = 11
_sel = _starts[:]
if len(_sel) > MAX_SHOTS:
    _idx = [round(i * (len(_sel) - 1) / (MAX_SHOTS - 1)) for i in range(MAX_SHOTS)]
    _sel = [_sel[i] for i in sorted(set(_idx))]
while len(_sel) < 8:
    _bounds = _sel + [len(_tokens)]
    _best = None
    for _a, _b in zip(_sel, _bounds[1:]):
        if _b - _a < 4:
            continue
        _m = (_a + _b) // 2
        if _m in _sel:
            continue
        if _best is None or (_b - _a) > _best[0]:
            _best = (_b - _a, _m)
    if _best is None:
        break
    _sel.append(_best[1])
    _sel.sort()

_FACE = ["neutralTalk", "dotSmile", "neutralTalk", "happyArcs", "worried", "neutralTalk", "dotSmile"]
_SCENES = ["street", "kitchen", "plaza", "dusk", "night", "dark", "street", "plaza",
           "night", "kitchen", "dusk", "street", "plaza"]

def _people(scene, i):
    face = _FACE[i % len(_FACE)]
    if scene == "plaza":
        acts = [A("ada", 0, 0, 5, face), A("shadow", 3.2, -0.5, 20, "deadpan", talk=False)]
    elif scene == "kitchen":
        acts = [A("ada", -4, -6, 15, face), A("shadow", -1.2, -6, 15, "deadpan", talk=False)]
    else:
        acts = [A("ada", -1.5, -6, 10, face), A("shadow", 1.6, -6, 10, "deadpan", talk=False)]
    if i % 3 == 0:
        acts = acts[:1]
    return acts

def _camera(scene, i):
    if scene == "plaza":
        x, z = 0, 0
        k = i % 3
        if k == 0:
            return med(x, z, side=3, dist=12, push=0.2)
        if k == 1:
            return close(x, z, side=-1.6, dist=8, push=0.24)
        return wide(x, z, side=7, dist=26, h=8, push=0.18, whip=(9 if i % 4 == 0 else None))
    if scene == "kitchen":
        if i % 2 == 0:
            return cam([-4, 4.6, -6], [4.5, 5.2, 2.4], push=0.18)
        return close(-1, -6, side=-1.6, dist=7.5, push=0.25)
    x, z = -1, -6
    k = i % 3
    if k == 0:
        return wide(x, z, side=8, dist=28, h=9, push=0.2, whip=(-9 if i % 4 == 0 else None))
    if k == 1:
        return med(x, z, side=2.5, dist=12, push=0.2)
    return close(x, z, side=-1.6, dist=8, push=0.24)

def _vfx(scene):
    if scene == "kitchen":
        return [props(*OVEN(1.4, -10.4))]
    if scene in ("night", "dark"):
        return [props(*LANTERN(1.9, 3.0, -4.8))]
    if scene == "dusk":
        return [props(*LAMP(-9, -16))]
    return []

def _crowds(scene, i):
    if i % 3 != 2:
        return []
    seed = i + 3
    if scene == "plaza":
        return [crowd([-10, -16, 10, -2], 22, "water", 0, 0, seed, mood="calm")]
    if scene in ("street", "dusk"):
        return [crowd([-8, -40, 12, -14], 26, "water", 0, 0, seed, mood="calm", walk=0.4)]
    if scene in ("night", "dark"):
        return [crowd([-9, -30, 11, -13], 18, "water", 0, 0, seed, mood="calm")]
    return []

MANUAL_SFX = {}
for _i, _cue in enumerate(_sel):
    _scene = _SCENES[_i % len(_SCENES)]
    S("auto%d" % (_i + 1), _cue, _scene, _people(_scene, _i), _camera(_scene, _i),
      vfx=_vfx(_scene), crowds=_crowds(_scene, _i),
      sound=("whoosh" if _i % 4 == 0 else None))

_speech_end = W[-1]["end"]
_end_hold = max(10, min(120, 900 - round(_speech_end * 30)))
story = {
    "audio": "audio/daily.wav",
    "endHoldFrames": _end_hold,
    "names": ["Ada", "Shadow", "Daily", "Shorts", "Explainer",
              "Science", "Explain", "Today", "Curious", "Why"],
    "shots": shots,
}
with open(os.path.join(HERE, "story.json"), "w") as f:
    json.dump(story, f, indent=1)
_span = sum((shots[i + 1]["cue"] - shots[i]["cue"]) for i in range(len(shots) - 1)) if len(shots) > 1 else 0
print("wrote story.json (%d shots, %d words + %d hold, speech end %.2fs)" % (
    len(shots), _span, _end_hold, _speech_end))
