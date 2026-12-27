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
from derive import Deriver, MODEL_PATH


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
    new = []
    for char, pos, reading in sorted(strict):
        opening = {"开": "開", "合": "合"}.get(pos.opening, "")
        new.append(Example(
            family(char),
            Q.features(pos.initial, pos.grade, pos.rhyme, pos.tone, opening),
            pos.voicing,
            (reading.initial, reading.final, DICTIONARY_TONES[reading.tone]),
            "词典",
        ))
    old = []
    for row in Q.load("aligned_v2.csv"):
        old.append(Example(
            family(row["char"]),
            Q.row_feat(row),
            row["zg_qingzhuo"],
            tuple(unicodedata.normalize("NFC", part) for part in (
                row["quan_initial"], row["quan_yunmu"], normalize_tone(row["quan_tone"])
            )),
            row["quan_type"],
        ))
    return new, old


def fit(rows):
    initial = Q.Hier(Q.INIT_KEYS, INIT_THRESHOLDS)
    rhyme = Q.Hier(Q.YUN_KEYS, YUN_THRESHOLDS)
    for row in rows:
        initial.add(row.features, row.reading[0])
        rhyme.add(row.features, row.reading[1])
    return initial, rhyme


def combine(new, old):
    seen = set()
    for row in new + old:
        f = row.features
        key = (row.family, f["init"], f["deng"], f["yun"], f["tone"], f["kh"], row.reading[:2])
        if key not in seen:
            seen.add(key)
            yield row


def predict(rules, tone_rule, row):
    initial, rhyme = rules
    f = row.features
    tone = normalize_tone(tone_rule.get(f["tone"] + "|" + row.voicing, ""))
    return initial.predict(f), rhyme.predict(f), tone


@dataclass
class Score:
    n: int = 0
    exact: int = 0
    initial: int = 0
    rhyme: int = 0
    tone: int = 0

    def add(self, predicted, expected):
        self.n += 1
        self.exact += predicted == expected
        self.initial += predicted[0] == expected[0]
        self.rhyme += predicted[1] == expected[1]
        self.tone += predicted[2] == expected[2]

    def percent(self, kind):
        return 100 * getattr(self, kind) / self.n

    def table(self):
        return " | ".join([f"{self.n:,}"] + [
            f"{self.percent(kind):.2f}%" for kind in ("exact", "initial", "rhyme", "tone")
        ])


def score(rows, rules, tone_rule):
    result = Score()
    for row in rows:
        result.add(predict(rules, tone_rule, row), row.reading)
    return result


METHODS = ("原训练资料", "只用新词典", "新词典＋旧明标文读", "新词典＋原训练资料")


def cross_validate(new, old, tone_rule, seed):
    families = sorted({row.family for row in new + old})
    random.Random(seed).shuffle(families)
    folds = {family: index % 5 for index, family in enumerate(families)}
    scores = defaultdict(Score)
    by_she = defaultdict(Score)
    for fold in range(5):
        new_train = [row for row in new if folds[row.family] != fold]
        old_train = [row for row in old if folds[row.family] != fold]
        new_test = [row for row in new if folds[row.family] == fold]
        old_test = [row for row in old if row.kind == "文读" and folds[row.family] == fold]
        old_marked = [row for row in old_train if row.kind == "文读"]
        training = (old_train, new_train, combine(new_train, old_marked), combine(new_train, old_train))
        for name, rows in zip(METHODS, training):
            rules = fit(rows)
            for source, test in (("新词典", new_test), ("旧明标文读", old_test)):
                for row in test:
                    result = predict(rules, tone_rule, row)
                    scores[source, name].add(result, row.reading)
                    if source == "新词典":
                        by_she[row.features["she"], name].add(result, row.reading)
    return scores, by_she


def active_rules(hierarchy):
    return [
        {key: value for key, value in table.items() if value[1] >= threshold}
        for table, threshold in zip(Q.dump(hierarchy), hierarchy.thresholds)
    ]


def candidate_model(new, old, released):
    training = list(combine(new, old))
    initial, rhyme = fit(training)
    with open(MODEL_PATH, encoding="utf-8") as fp:
        original_metadata = json.load(fp)["meta"]
    metadata = {
        "stage": "dictionary",
        "source": "闽南方言大词典单一地位文读与原泉州对齐资料",
        "n_rows": len(training),
        "n_families": len({row.family for row in training}),
        "notes": "声母韵母重估，沿用现行八调映射。评估新词典时合并两类去声。",
    }
    for key in ("init_thresholds", "yun_thresholds", "init_level_names", "yun_level_names"):
        metadata[key] = original_metadata[key]
    candidate = {
        "meta": metadata,
        "tone_rule": released.tone_rule,
        "init_levels": active_rules(initial),
        "yun_levels": active_rules(rhyme),
    }
    loaded = Q.deser(candidate)
    with (ROOT / "data" / "processed" / "tshet_enum.json").open(encoding="utf-8") as fp:
        inventory = json.load(fp)
    changed = Counter()
    for item in inventory:
        f = Q.features(item["母"], item["等"], item["韻"], item["聲"], item["呼"] or "", item["類"] or "")
        current = (loaded.init.predict(f), loaded.yun.predict(f))
        assert (initial.predict(f), rhyme.predict(f)) == current, item
        changed["initial"] += current[0] != released.m.init.predict(f)
        changed["rhyme"] += current[1] != released.m.yun.predict(f)
    CANDIDATE_PATH.write_text(json.dumps(candidate, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(inventory), changed


def report(new, old, released, first, second, by_she, compared, changed):
    baseline = score(new, (released.m.init, released.m.yun), released.tone_rule)
    old_families = {row.family for row in old}
    outside = [row for row in new if row.family not in old_families]
    unseen = score(outside, (released.m.init, released.m.yun), released.tone_rule)
    text = [
        "# 泉州文读推导器复评", "",
        "用《闽南方言大词典》泉州文读重新评估现行推导器，再比较是否值得把词典资料加入规则估计。",
        "",
        "## 评估口径", "",
        f"新词典测试集为中古地位唯一的 {len(new):,} 条文读配对。旧测试集为泉州同音字汇的 626 条明标文读配对。",
        "每次五折均先按同字及简繁候选并组，再分训练与测试。一个测试字组同时从两份训练资料中剔除。"
        "只从新词典取不依赖今调筛选的单一地位样本。同一字有多条文读时逐条比对，整字须声母、韵母、调类同时相同。",
        "这组实验固定四级声母和八级韵母回退及原有支撑门槛，仅比较训练资料。"
        "新词典只用 ⁵ 记去声，因此新旧资料的评分均合并阴去、阳去。旧字汇原先按预期声调参与配对，旧表的声调成绩受这个条件影响。",
        "",
        "## 已发布的推导器", "",
        "| 测试范围 | 配对数 | 整字 | 声母 | 韵母 | 调类 |",
        "|---|---:|---:|---:|---:|---:|",
        f"| 新词典所有单一地位配对 | {baseline.table()} |",
        f"| 新词典中旧训练表未收的字组 | {unseen.table()} |",
        "",
        "第一行包含两份字汇重叠的字，因此是现行推导器对整批资料的符合率。"
        "第二行样本较少，且有较多和通常调类不合的字音，代表本组未收字的表现。",
        "",
        "## 同折比较", "",
        "下表是第一组五折。第二组重新分折，用于查看结论是否受分折影响。",
        "",
        "| 训练资料 | 测试资料 | 配对数 | 整字 | 声母 | 韵母 | 调类 |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for name in METHODS:
        for source in ("新词典", "旧明标文读"):
            text.append(f"| {name} | {source} | {first[source, name].table()} |")
    text.extend(["", "| 训练资料 | 新词典整字（第二组） | 旧明标文读整字（第二组） |",
                 "|---|---:|---:|"])
    for name in METHODS:
        text.append(f"| {name} | {second['新词典', name].percent('exact'):.2f}% | "
                    f"{second['旧明标文读', name].percent('exact'):.2f}% |")
    text.extend(["", "## 哪里值得更新", "",
                 "将新词典加入原训练资料，两组分折的新词典整字准确率均有小幅提升。"
                 "这份候选规则重估声母、韵母的各级众数，继续使用现行声调对应。"
                 "它采用全部可用配对重新拟合。下方分摄数字来自第一组的留出测试。",
                 "",
                 "| 韵摄 | 配对数 | 原资料整字 | 合并资料整字 | 原资料韵母 | 合并资料韵母 |",
                 "|---|---:|---:|---:|---:|---:|"])
    for she in dict.fromkeys(Q.YUN_SHE.values()):
        original, merged = (by_she[she, name] for name in (METHODS[0], METHODS[3]))
        text.append(f"| {she} | {original.n} | {original.percent('exact'):.2f}% | {merged.percent('exact'):.2f}% | "
                    f"{original.percent('rhyme'):.2f}% | {merged.percent('rhyme'):.2f}% |")
    text.extend(["", "**江摄。** 词典扩大了 ak 一支的样本，匣二江入的推导随之从 ɔk 改为 ak，「學」由 hɔk 阳入改推 hak 阳入。江摄入声的 ɔk、iɔk 仍有实录，不能据一字把整个摄一律归 ak。",
                 "", "**果摄。** 歌一有 ɔ、o 等读法。加入词典后，见母歌一开口的推导可由鼻化的 ɔ̃ 改为 ɔ，如「哥」。不过第一组果摄整字准确率持平，每字择一的规则难以覆盖同条件下并存的读法。",
                 "", "**声调。** 两批资料使用的调号体系有差别，新词典又有不合通常对应的字音。此次分折中的声调得分用于衡量现行对应与资料的符合程度。",
                 "", f"候选规则写出后，用 Python 重新载入并比对拟合时的结果，{compared:,} 条切韵音韵地位的声母和韵母均一致。"
                 f"与现行规则比较，声母有 {changed['initial']} 处变化，韵母有 {changed['rhyme']} 处变化。",
                 "", "Python 调用示例", "", "```sh",
                 "python src/derive.py --model model/rules_model_dictionary.json 匣 二 江 江 入 開 全濁",
                 "```", "", "复评命令为 `python src/evaluate_dictionary_rules.py`。 [新词典归派报告](09_泉州文读历史归派_大词典资料.md)", ""])
    REPORT_PATH.write_text("\n".join(text), encoding="utf-8")
    print("现行规则在完整新词典样本上的成绩", baseline.table())
    for source in ("新词典", "旧明标文读"):
        for name in (METHODS[0], METHODS[3]):
            print(source, name, first[source, name].table(), second[source, name].table())


def main():
    new, old = prepare_data()
    released = Deriver()
    first, by_she = cross_validate(new, old, released.tone_rule, seed=7)
    second, _ = cross_validate(new, old, released.tone_rule, seed=41)
    compared, changed = candidate_model(new, old, released)
    report(new, old, released, first, second, by_she, compared, changed)


if __name__ == "__main__":
    main()
