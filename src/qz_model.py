# -*- coding: utf-8 -*-
"""qz_model.py — 中古音 -> 泉州文读 推导模型（v2）共享库

被 derive.py（Python 引擎）、stage3_build_web.py（网页/官方方案生成器）
与 src/verify/ 下的校验脚本共同引用，保证三端规则完全一致。

关键设计
--------
* 声母规则：层级回退 [(母,平仄,輕唇), (母,平仄), (母,輕唇), (母)]
* 韵母规则：层级回退 [(韻,等,呼,舒入,聲組), (韻,等,呼,舒入), (韻,呼,舒入),
                        (攝,等,呼,舒入,聲組), (攝,等,呼,舒入), (攝,呼,舒入), (攝,舒入), (攝)]
* 「呼」(開/合) 采用规范函数 canon_kh()，Python 端与 tshet-uinh 的 音韻地位.呼 语义一致：
    - 脣音：tshet-uinh 无呼 -> 用韻目默认呼（開/合），中立韻记为空串
    - 非脣音：取描述/反切表所载真实呼；无法确定时用韻目默认呼，中立韻记空串
"""
import csv, os, collections, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.path.dirname(HERE), "data", "processed")

_spec = importlib.util.spec_from_file_location("b1", os.path.join(HERE, "build_step1.py"))
b1 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(b1)
YUN = b1.YUN
YUN_DENG = b1.YUN_DENG

YUN_SE = {y: kh for y, (_she, kh) in YUN.items()}          # 韻目 -> 默認呼
YUN_SHE = {y: she for y, (she, _kh) in YUN.items()}
_FB = None

def _fb():
    global _FB
    if _FB is None:
        _FB = b1.build_status_fallback()
    return _FB

QINGCHUN_YUN = {"東","董","送","屋","鍾","腫","用","燭","微","尾","未","虞","麌","遇",
                "廢","文","吻","問","物","元","阮","願","月","陽","養","漾","藥",
                "凡","范","梵","乏"}

# tshet-uinh 的 母 用字 → 本模型鍵（羣→群、孃→娘、云→云(喻三)、以→以(喻四)）
MOU_ALIAS = {"羣": "群", "孃": "娘", "云": "云(喻三)", "以": "以(喻四)"}

def norm_mou(mou):
    return MOU_ALIAS.get(mou, mou)

def base(mou):
    return norm_mou(mou).split("(")[0]

def is_lip_init(mou):
    return base(mou) in "幫滂並明"

def shuru(tone):
    return "入" if tone == "入" else "舒"

def pz(tone):
    return "平" if tone == "平" else "仄"

def shengzu(mou):
    b = base(mou)
    if b in "幫滂並明": return "唇"
    if b in "端透定泥": return "舌頭"
    if b in "知徹澄娘": return "舌上"
    if b == "來": return "半舌"
    if b in "精清從心邪": return "齒頭"
    if b in "莊初崇生俟": return "正齒二"
    if b in "章昌船書常": return "正齒三"
    if b == "日": return "半齒"
    if b in "見溪群疑": return "牙"
    if b in "影云以": return "喉影"
    if b in "曉匣": return "喉曉"
    return "?"

def g5(mou):
    b = base(mou)
    if b in "幫滂並明": return "唇"
    if b in "端透定泥知徹澄娘來": return "舌"
    if b in "精清從心邪莊初崇生俟章昌船書常日": return "齿"
    if b in "見溪群疑": return "牙"
    if b in "曉匣影云以": return "喉"
    return "?"

def is_lip(mou, deng, yun):
    """轻唇条件特征；是否读 h 仍由模型表决定（当前为幫、滂、並）。"""
    return is_lip_init(mou) and deng == "三" and yun in QINGCHUN_YUN

def canon_kh(mou, deng, yun, tone, cn, kaihe):
    """规范「呼」，与 tshet-uinh 音韻地位.呼 对齐；不确定时空串。

    脣音（幫滂並明）在切韻中无開合对立 —— tshet-uinh 对这类音韻地位给出 呼=null，
    因此这里也必须忽略描述/反切所载开合，一律取韻目默认呼，才能两端一致。
    """
    if not is_lip_init(mou):
        if kaihe in ("開", "合"):
            return kaihe
        nd = "" if deng == "三" else deng
        for k in ((base(mou), yun, tone, nd, cn), (mou, yun, tone, nd, cn)):
            v = _fb().get(k)
            if v in ("開", "合"):
                return v
    d = YUN_SE.get(yun, "")
    return d if d in ("開", "合") else ""

# ------------------------------------------------------------------ 特征
def features(init, deng, yun, tone, kaihe, cn=""):
    return dict(init=norm_mou(init), deng=deng, yun=yun, tone=tone, she=YUN_SHE.get(yun, "?"),
                kh=canon_kh(init, deng, yun, tone, cn, kaihe),
                sr=shuru(tone), pz=pz(tone),
                lip="1" if is_lip(init, deng, yun) else "0",
                sz=shengzu(init), g5=g5(init))

INIT_KEYS = [
    lambda f: "|".join([f["init"], f["pz"], f["lip"]]),
    lambda f: "|".join([f["init"], f["pz"]]),
    lambda f: "|".join([f["init"], f["lip"]]),
    lambda f: f["init"],
]
YUN_KEYS = [
    lambda f: "|".join([f["yun"], f["deng"], f["kh"], f["sr"], f["sz"]]),
    lambda f: "|".join([f["yun"], f["deng"], f["kh"], f["sr"]]),
    lambda f: "|".join([f["yun"], f["kh"], f["sr"]]),
    lambda f: "|".join([f["she"], f["deng"], f["kh"], f["sr"], f["sz"]]),
    lambda f: "|".join([f["she"], f["deng"], f["kh"], f["sr"]]),
    lambda f: "|".join([f["she"], f["kh"], f["sr"]]),
    lambda f: "|".join([f["she"], f["sr"]]),
    lambda f: f["she"],
]

# ------------------------------------------------------------------ 层级回退表
class Hier:
    def __init__(self, levels, thresholds=None):
        self.levels = levels
        self.thresholds = thresholds or [1] * len(levels)
        self.tabs = [collections.defaultdict(collections.Counter) for _ in levels]
    def add(self, feat, gold):
        for i, kf in enumerate(self.levels):
            self.tabs[i][kf(feat)][gold] += 1
    def predict(self, feat):
        for i, kf in enumerate(self.levels):
            c = self.tabs[i].get(kf(feat))
            if c and sum(c.values()) >= self.thresholds[i]:
                return c.most_common(1)[0][0]
        agg = collections.Counter()
        for v in self.tabs[-1].values(): agg.update(v)
        return agg.most_common(1)[0][0] if agg else ""

def row_feat(r):
    return features(r["zg_init"], r["zg_deng"], r["zg_yun"], r["zg_tone"],
                    r["zg_kaihe"], r.get("zg_cn", ""))

def load(name):
    with open(os.path.join(D, name), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))

def fit_tone(rows):
    tc = collections.defaultdict(collections.Counter)
    for r in rows:
        tc[r["zg_tone"] + "|" + r["zg_qingzhuo"]][r["quan_tone"]] += 1
    out = {}
    for k, c in tc.items():
        out[k] = c.most_common(1)[0][0]
    return out

def build(rows, init_thr=None, yun_thr=None):
    tone = fit_tone(rows)
    hi = Hier(INIT_KEYS, init_thr); hy = Hier(YUN_KEYS, yun_thr)
    for r in rows:
        f = row_feat(r); hi.add(f, r["quan_initial"]); hy.add(f, r["quan_yunmu"])
    return dict(tone_rule=tone, init=hi, yun=hy)

def predict(m, feat):
    t = m["tone_rule"].get(feat["tone"] + "|" + feat.get("qz", ""), "")
    return m["init"].predict(feat), m["yun"].predict(feat), t

# ------------------------------------------------------------------ 序列化
def dump(hi):
    """输出 [finest..coarsest] 列表，每级 {key: [值, 支撑数]}"""
    out = []
    for tab in hi.tabs:
        out.append({k: [c.most_common(1)[0][0], sum(c.values())] for k, c in tab.items()})
    return out

def ser(m):
    return dict(tone_rule=m["tone_rule"], init_levels=dump(m["init"]), yun_levels=dump(m["yun"]))

def deser(s):
    class M: pass
    m = M()
    m.tone_rule = s["tone_rule"]
    for name, lv in (("init", s["init_levels"]), ("yun", s["yun_levels"])):
        h = Hier(INIT_KEYS if name == "init" else YUN_KEYS)
        for tab, t in zip(h.tabs, lv):
            for k, v in t.items():
                tab[k][v[0]] += v[1]
        setattr(m, name, h)
    return m
