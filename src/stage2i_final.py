# -*- coding: utf-8 -*-
"""Stage 2 final: fit the v2 model on all gold data, prune redundant table
entries (verified loss-free), write rules_model_v2.json + stage2_metrics_v2.json."""
import os, sys, json, collections, copy, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qz_model as Q

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(PROJ, "data", "processed")

INIT_THR = [1, 1, 1, 1]
YUN_THR  = [3, 3, 3, 3, 1, 1, 1, 1]

rows = Q.load("aligned_v2.csv")
enum = json.load(open(os.path.join(D, "tshet_enum.json"), encoding="utf-8"))

def enum_feat(e):
    tone = e["聲"]
    return Q.features(e["母"], e["等"], e["韻"], tone, e["呼"] or "", e["類"] or "")

TONE_T = {1: "平", 2: "上", 3: "去", 4: "入", "平": "平", "上": "上", "去": "去", "入": "入"}
for e in enum:
    e["_tone"] = TONE_T.get(e["聲"], e["聲"])

feats_rows = [Q.row_feat(r) for r in rows]
feats_enum = [enum_feat(e) for e in enum]

# exhaustive synthetic feats covering the entire key space, so that pruning is
# validated not only on observed data but on every (韻,等,呼,舒入,聲組) combination
_yuns = sorted({f["yun"] for f in feats_rows + feats_enum})
_szs = sorted({f["sz"] for f in feats_rows + feats_enum})
_syn = []
for y in _yuns:
    for d in ("一", "二", "三", "四"):
        for k in ("", "開", "合"):
            for s in ("舒", "入"):
                for z in _szs:
                    _syn.append(dict(init="X", deng=d, yun=y, tone="平" if s == "舒" else "入",
                                     she=Q.YUN_SHE.get(y, "?"), kh=k, sr=s, pz="平",
                                     lip="0", sz=z, g5="?"))
_all = feats_rows + feats_enum + _syn

# ---------------- fit ----------------
m = Q.build(rows, INIT_THR, YUN_THR)

# ---------------- prune (loss-free, verified) ----------------
def prune(h):
    p = Q.Hier(h.levels, h.thresholds)
    for tab, t in zip(p.tabs, h.tabs):
        for k, c in t.items(): tab[k] = collections.Counter(c)
    # representatives: one feat per distinct FULL key chain (resolution depends on
    # the finer levels too, so the suffix alone is not enough)
    full = dict()
    for f in _all:
        full.setdefault(tuple(kf(f) for kf in h.levels), f)
    chains = list(full.keys())
    removed = 0
    # never prune the coarsest level: it also supplies the global-majority fallback
    for i in range(len(h.levels) - 2, -1, -1):
        by_key = collections.defaultdict(list)
        for key in chains:
            by_key[key[i]].append(full[key])
        for k, reps in list(by_key.items()):
            if k not in p.tabs[i]: continue
            before = [p.predict(rep) for rep in reps]
            del p.tabs[i][k]
            after = [p.predict(rep) for rep in reps]
            if before == after:
                removed += 1
            else:
                p.tabs[i][k] = h.tabs[i][k]
    return p, removed

pi, ri = prune(m["init"])
py, ry = prune(m["yun"])

# verify loss-free on every observed feature
def check(h1, h2, feats):
    bad = 0
    for f in feats:
        if h1.predict(f) != h2.predict(f): bad += 1
    return bad

print("init pruned entries:", ri, "| yun pruned entries:", ry)
_bad = [f for f in _all if m["yun"].predict(f) != py.predict(f)]
print("verification mismatches — init:", check(m["init"], pi, _all), "yun:", len(_bad))
for f in _bad[:6]:
    print("   MISMATCH", {k: f[k] for k in ("init", "deng", "yun", "tone", "kh", "sz", "she", "sr")},
          "full=", m["yun"].predict(f), "pruned=", py.predict(f))
    for i, kf in enumerate(py.levels):
        c = py.tabs[i].get(kf(f))
        print("      L%d %-24s %s" % (i+1, kf(f), ("n=%d" % sum(c.values())) if c else "-"))

# ---------------- coverage on the real engine's inventory ----------------
cov = collections.Counter()
for f in feats_enum:
    lvl = None
    for i, kf in enumerate(py.levels):
        c = py.tabs[i].get(kf(f))
        if c and sum(c.values()) >= py.thresholds[i]:
            lvl = i; break
    cov["L%d" % (lvl + 1) if lvl is not None else "global"] += 1
print("韵母规则在 3804 音节上的生效层级:", dict(cov))

# ---------------- metrics (5-fold CV by char) ----------------
chars = sorted(set(r["char"] for r in rows))
random.Random(7).shuffle(chars)
fold_of = {c: i % 5 for i, c in enumerate(chars)}
res = collections.defaultdict(lambda: dict(n=0, ex=0, ini=0, yun=0, tone=0))
for k in range(5):
    tr = [r for r in rows if fold_of[r["char"]] != k]
    te = [r for r in rows if fold_of[r["char"]] == k]
    mm = Q.build(tr, INIT_THR, YUN_THR)
    for r in te:
        f = Q.row_feat(r)
        i, y = mm["init"].predict(f), mm["yun"].predict(f)
        t = mm["tone_rule"].get(r["zg_tone"] + "|" + r["zg_qingzhuo"], "")
        gi, gy, gt = r["quan_initial"], r["quan_yunmu"], r["quan_tone"]
        for sub in ("ALL", r["quan_type"]):
            d = res[sub]; d["n"] += 1
            d["ini"] += i == gi; d["yun"] += y == gy; d["tone"] += t == gt
            d["ex"] += (i, y, t) == (gi, gy, gt)

def pct(d, key): return round(100 * d[key] / d["n"], 2)
metrics = {}
for sub in ("文读", "主读音", "ALL"):
    d = res[sub]
    metrics[sub] = dict(n=d["n"], exact=pct(d, "ex"), init=pct(d, "ini"),
                        yun=pct(d, "yun"), tone=pct(d, "tone"))
print(json.dumps(metrics, ensure_ascii=False, indent=1))

# ---------------- serialise ----------------
model = {
    "meta": {
        "stage": "2-v2", "pipeline": "build_quanzhou_v2 -> build_aligned_v2 -> stage2i_final",
        "gold_def": "文讀(=) 恒为基准；主讀音仅在「该字该调无文讀标记」时计入",
        "n_rows": len(rows), "n_chars": len(chars),
        "init_thresholds": INIT_THR, "yun_thresholds": YUN_THR,
        "init_level_names": ["母|平仄|輕唇", "母|平仄", "母|輕唇", "母"],
        "yun_level_names": ["韻|等|呼|舒入|聲組", "韻|等|呼|舒入", "韻|呼|舒入",
                            "攝|等|呼|舒入|聲組", "攝|等|呼|舒入", "攝|呼|舒入",
                            "攝|舒入", "攝"],
        "notes": "呼=canon_kh()：脣音按韻目默認呼，中立韻空串；与 tshet-uinh 音韻地位.呼 对齐",
    },
    "tone_rule": m["tone_rule"],
    "metrics": metrics,
    "yun_coverage_levels": dict(cov),
    "init_levels": Q.dump(pi),
    "yun_levels": Q.dump(py),
}
out = os.path.join(PROJ, "model", "rules_model_v2.json")
json.dump(model, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", out)
for i, lv in enumerate(model["yun_levels"]): print("  yun L%d: %d entries" % (i+1, len(lv)))
for i, lv in enumerate(model["init_levels"]): print("  init L%d: %d entries" % (i+1, len(lv)))
# metrics json
json.dump(metrics, open(os.path.join(PROJ, "model", "stage2_metrics_v2.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
