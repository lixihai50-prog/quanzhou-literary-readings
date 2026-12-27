# -*- coding: utf-8 -*-
"""Build the corrected 中古×泉州文读 aligned corpus (v2).

Gold 文读 definition (fixes a bug in the v1 pipeline):
  * a reading explicitly marked '='  -> 文读, always gold
  * an unmarked 主读音 is gold ONLY when the same char has NO '=' reading in
    the same 泉州 tone  (otherwise the unmarked form is the colloquial default,
    i.e. effectively 白读)
  * readings explicitly marked '-' -> 白读, excluded from the 文读 target

Outputs: aligned_v2.csv, aligned_v2_train.csv, aligned_v2_test.csv
"""
import csv, os, random

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")

def exp_quan_tone(tone, qz):
    if tone == "平": return "阴平" if qz in ("全清", "次清") else "阳平"
    if tone == "上": return "阴上" if qz in ("全清", "次清", "次濁") else "阳上"
    if tone == "去": return "阴去" if qz in ("全清", "次清") else "阳去"
    if tone == "入": return "阴入" if qz in ("全清", "次清") else "阳入"
    return None

def load(name, D=D):
    with open(os.path.join(D, name), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))

def main():
    zg = load("zhonggu_status.csv")
    qz = load("quanzhou_readings_v2.csv")

    # which (char, tone) have an explicit 文读
    wen_tone = set()
    for r in qz:
        if r["type"] == "文读":
            wen_tone.add((r["char"], r["tone_label"]))

    gold = []
    dropped_default = dropped_bai = 0
    for r in qz:
        ct = (r["char"], r["tone_label"])
        if r["type"] == "文读":
            gold.append(r)
        elif r["type"] == "主读音":
            if ct in wen_tone:
                dropped_default += 1      # colloquial default, 文读 exists elsewhere
            else:
                gold.append(r)
        else:
            dropped_bai += 1
    print("gold rows:", len(gold), "chars:", len(set(r['char'] for r in gold)),
          "| dropped default:", dropped_default, "| dropped 白读:", dropped_bai)

    zg_by = {}
    for r in zg: zg_by.setdefault(r["char"], []).append(r)
    qz_by = {}
    for r in gold: qz_by.setdefault(r["char"], []).append(r)
    # NOTE: iterate in sorted order — iterating a set of str directly is
    # non-deterministic across processes (PYTHONHASHSEED), and row order feeds
    # tie-breaking inside the model, which would make the pipeline irreproducible.
    common = sorted(set(zg_by) & set(qz_by))
    print("chars with both MC & 泉州:", len(common))

    aligned = []
    unmatched_zg = 0
    for c in common:
        zlist = zg_by[c]; qlist = qz_by[c]
        q_by_tone = {}
        for q in qlist: q_by_tone.setdefault(q["tone_label"], []).append(q)
        for z in zlist:
            et = exp_quan_tone(z["tone"], z["qingzhuo"])
            if et and et in q_by_tone:
                for q in q_by_tone[et]:
                    aligned.append(dict(
                        char=c,
                        zg_init=z["init"], zg_deng=z["deng"], zg_yun=z["yun"],
                        zg_she=z["she"], zg_tone=z["tone"], zg_kaihe=z["kaihe"],
                        zg_qingzhuo=z["qingzhuo"], zg_cn=z["cn"], zg_xiaoyun=z["xiaoyun"],
                        quan_initial=q["initial"], quan_yunmu=q["yunmu"],
                        quan_tone=q["tone_label"], quan_type=q["type"]))
            else:
                unmatched_zg += 1
    print("aligned rows:", len(aligned), "chars:", len(set(a['char'] for a in aligned)),
          "| unmatched MC rows:", unmatched_zg)

    cols = ["char","zg_init","zg_deng","zg_yun","zg_she","zg_tone","zg_kaihe","zg_qingzhuo",
            "zg_cn","quan_initial","quan_yunmu","quan_tone","quan_type","zg_xiaoyun"]
    with open(os.path.join(D, "aligned_v2.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
        for a in aligned: w.writerow({c: a.get(c, "") for c in cols})

    random.seed(42)
    chars = sorted(set(a["char"] for a in aligned))
    random.shuffle(chars)
    cut = int(len(chars) * 0.8)
    tr = set(chars[:cut]); te = set(chars[cut:])
    for name, sel in (("aligned_v2_train.csv", tr), ("aligned_v2_test.csv", te)):
        with open(os.path.join(D, name), "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
            for a in aligned:
                if a["char"] in sel: w.writerow({c: a.get(c, "") for c in cols})
    print("train rows:", sum(1 for a in aligned if a['char'] in tr),
          "test rows:", sum(1 for a in aligned if a['char'] in te))

if __name__ == "__main__":
    main()
