# -*- coding: utf-8 -*-
"""Rebuild the Quanzhou reading inventory directly from the MCPDict 漢字音典 TSV.

TSV grammar (verified):
    <line starting with '#'>      -> 韵母 section header, e.g. "#a"
    <initial>\t<body>            -> one 声母 row for the current 韵母
    body: [n] tone-slot (1..8), then headwords; each headword may carry
          '=' (文讀) or '-' (白讀) and an optional {gloss}.
Anything unmarked is the 主读音 (default exponent).

Output: data/quanzhou_readings_v2.csv  (char, initial, yunmu, tone_slot, tone_label, type)
        data/quanzhou_wen_v2.csv       (only 文读 rows)
"""
import csv, os, re, unicodedata

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")

TONE_LABEL = {"1": "阴平", "2": "阳平", "3": "阴上", "4": "阳上",
              "5": "阴去", "6": "阳去", "7": "阴入", "8": "阳入"}

def is_han(ch):
    if ch == "\u25a1":            # □ placeholder = unknown character
        return False
    try:
        return unicodedata.name(ch).startswith("CJK")
    except ValueError:
        return False

def parse():
    rows = []
    yun = None
    with open(os.path.join(RAW, "quanzhou.tsv"), encoding="utf-8") as fh:
        raw = fh.read()
    for line in raw.split("\n"):
        if line.startswith("#"):
            yun = line[1:].strip()
            continue
        if "\t" not in line:
            continue
        init, body = line.split("\t", 1)
        init = init.strip()
        if not init or not yun:
            continue
        tone = None
        i = 0; n = len(body)
        while i < n:
            ch = body[i]
            if ch == "[":
                j = body.find("]", i)
                if j < 0: break
                tone = body[i+1:j].strip()
                i = j + 1
                continue
            if ch == "{":                       # gloss -> skip
                depth = 1; i += 1
                while i < n and depth:
                    if body[i] == "{": depth += 1
                    elif body[i] == "}": depth -= 1
                    i += 1
                continue
            if is_han(ch):
                i += 1
                typ = "主读音"
                if i < n and body[i] == "=":
                    typ = "文读"; i += 1
                elif i < n and body[i] == "-":
                    typ = "白读"; i += 1
                rows.append(dict(char=ch, initial=init, yunmu=yun,
                                 tone_slot=tone, tone_label=TONE_LABEL.get(tone, ""),
                                 type=typ))
                continue
            i += 1
    return rows

def main():
    rows = parse()
    cols = ["char", "initial", "yunmu", "tone_slot", "tone_label", "type"]
    # de-duplicate identical entries
    seen = set(); uniq = []
    for r in rows:
        k = tuple(r[c] for c in cols)
        if k in seen: continue
        seen.add(k); uniq.append(r)
    with open(os.path.join(D, "quanzhou_readings_v2.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
        for r in uniq: w.writerow(r)
    wen = [r for r in uniq if r["type"] == "文读"]
    with open(os.path.join(D, "quanzhou_wen_v2.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
        for r in wen: w.writerow(r)
    import collections
    print("parsed rows:", len(rows), "unique:", len(uniq), "chars:", len(set(r['char'] for r in uniq)))
    print("by type:", collections.Counter(r["type"] for r in uniq))
    print("韵母 sections:", len(set(r["yunmu"] for r in uniq)))
    print("文读 chars:", len(set(r['char'] for r in wen)))
    # sanity: known 文读 cases
    for c in "麻爬把飽拋風法文":
        print(" ", c, [ (r["initial"]+r["yunmu"], r["tone_label"], r["type"]) for r in uniq if r["char"]==c ])

if __name__ == "__main__":
    main()
