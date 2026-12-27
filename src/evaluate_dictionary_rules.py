# -*- coding: utf-8 -*-
"""Evaluate the released rules and fit an optional dictionary-based ruleset."""

import json
import random
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import qz_model as Q
from analyze_quanzhou_dictionary import collect, variants


ROOT = Path(__file__).resolve().parent.parent
CANDIDATE_PATH = ROOT / "model" / "rules_model_dictionary.json"
REPORT_PATH = ROOT / "docs" / "10_泉州文读推导器复评.md"
INIT_THRESHOLDS = [1, 1, 1, 1]
YUN_THRESHOLDS = [3, 3, 3, 3, 1, 1, 1, 1]
DICTIONARY_TONES = dict(zip("¹²³⁴⁵⁶⁷⁸", ("阴平", "阳平", "阴上", "阳上", "去声", "去声", "阴入", "阳入")))


@dataclass
class Example:
    family: str
    features: dict
    voicing: str
    reading: tuple
    kind: str


def spelling_families(spellings):
    parents = {}

    def family(char):
        char = unicodedata.normalize("NFKC", char)
        path = []
        while char in parents:
            path.append(char)
            char = parents[char]
        for alias in path:
            parents[alias] = char
        return char

    for char, alternatives in spellings.items():
        for alternate in alternatives:
            first, second = sorted((family(char), family(alternate)))
            if first != second:
                parents[second] = first
    return family


def normalize_tone(tone):
    return "去声" if tone in ("阴去", "阳去") else tone


def prepare_data():
    spellings = variants()
    family = spelling_families(spellings)
    strict, _, _, _, _ = collect(spellings)
    return [Example(family(char), Q.features(pos.initial, pos.grade, pos.rhyme, pos.tone,
                    {"开": "開", "合": "合"}.get(pos.opening, "")), pos.voicing,
                    (reading.initial, reading.final, DICTIONARY_TONES[reading.tone]), "词典")
            for char, pos, reading in sorted(strict)]


def fit(rows):
    initial = Q.Hier(Q.INIT_KEYS, INIT_THRESHOLDS)
    rhyme = Q.Hier(Q.YUN_KEYS, YUN_THRESHOLDS)
    tone_counts = defaultdict(Counter)
    for row in rows:
        initial.add(row.features, row.reading[0])
        rhyme.add(row.features, row.reading[1])
        tone_counts[row.features["tone"] + "|" + row.voicing][row.reading[2]] += 1
    tones = {key: counts.most_common(1)[0][0] for key, counts in tone_counts.items()}
    return initial, rhyme, tones


def main():
    rows = prepare_data()
    families = sorted({row.family for row in rows})
    random.Random(7).shuffle(families)
    folds = {family: index % 5 for index, family in enumerate(families)}
    scores = Counter()
    for fold in range(5):
        initial, rhyme, tones = fit([row for row in rows if folds[row.family] != fold])
        for row in rows:
            if folds[row.family] != fold:
                continue
            predicted = (initial.predict(row.features), rhyme.predict(row.features),
                         tones.get(row.features["tone"] + "|" + row.voicing, ""))
            scores["声母"] += predicted[0] == row.reading[0]
            scores["韵母"] += predicted[1] == row.reading[1]
            scores["声调"] += predicted[2] == row.reading[2]
            scores["整音"] += predicted == row.reading
    initial, rhyme, tones = fit(rows)
    def active(hierarchy):
        return [{k: v for k, v in table.items() if v[1] >= threshold}
                for table, threshold in zip(Q.dump(hierarchy), hierarchy.thresholds)]
    model = {"meta": {"stage": "dictionary", "source": "闽南方言大词典泉州文读单一地位配对",
             "n_rows": len(rows), "n_families": len(families),
             "init_thresholds": INIT_THRESHOLDS, "yun_thresholds": YUN_THRESHOLDS},
             "tone_rule": tones, "init_levels": active(initial), "yun_levels": active(rhyme)}
    CANDIDATE_PATH.write_text(json.dumps(model, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("五折交叉验证",len(rows),{k:round(v/len(rows)*100,2) for k,v in scores.items()})


if __name__ == "__main__":
    main()
