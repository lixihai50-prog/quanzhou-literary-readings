# -*- coding: utf-8 -*-
"""Compare the dictionary's Quanzhou literary readings with Guangyun."""

import csv
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

import qz_model as Q


ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "comparison"
SOURCE = DATA / "闽南方言大词典_泉州纯注音文白.tsv"
AUDIT = DATA / "泉州文读_廣韻配对.tsv"
REPORT = ROOT / "docs" / "09_泉州文读历史归派_大词典资料.md"
OPENCC = "https://raw.githubusercontent.com/BYVoid/OpenCC/ver.1.1.9/data/dictionary"
TONE_NUMBERS = "¹²³⁴⁵⁶⁷⁸"
TONE_NAMES = dict(zip(TONE_NUMBERS, ("阴平", "阳平", "阴上", "阳上", "去声", "去声", "阴入", "阳入")))
NEUTRAL = set("東冬鍾江模尤侯")
GROUP_NAMES = {
    "唇": "幫组", "舌頭": "端组", "舌上": "知组", "半舌": "來母",
    "齒頭": "精组", "正齒二": "莊组", "正齒三": "章组", "半齒": "日母",
    "牙": "見组", "喉影": "影云以", "喉曉": "曉匣",
}
INITIALS = (
    ("tsh", "tsʰ"), ("ts", "ts"), ("ph", "pʰ"), ("th", "tʰ"), ("kh", "kʰ"),
    ("g", "ɡ"), ("p", "p"), ("b", "b"), ("m", "m"), ("t", "t"), ("n", "n"),
    ("l", "l"), ("s", "s"), ("k", "k"), ("h", "h"), ("ŋ", "ŋ"),
)
IPA = re.compile(r"[a-zɡəɔɯŋãĩũẽõɛʔɲʰʊɪœü̩̃̍]+")
TONED = re.compile(rf"(.+)([{TONE_NUMBERS}])$")
PRIORITY = "東中風法文上字知定澄所子前後武房家花學江雙腔缸京明聲生正星百白石心金天先寒門官關安眞真春新魚雨五吳初古母語有武書世支枝事至志飛微尾威東冬忠終同力直得德茶山生交高刀口久首頭葉十答黑合月國出一八讀色竹目答答知"


@dataclass(frozen=True, order=True)
class Position:
    initial: str
    rhyme: str
    grade: str
    opening: str
    tone: str
    voicing: str

    @property
    def she(self):
        return Q.YUN_SHE[self.rhyme]

    @property
    def group(self):
        return Q.shengzu(self.initial)

    @property
    def checked(self):
        return "入" if self.tone == "入" else "舒"

    def display(self):
        return f"{self.initial}{self.grade}{self.rhyme}{self.opening}{self.tone}"


@dataclass(frozen=True, order=True)
class Reading:
    initial: str
    final: str
    tone: str

    def display(self):
        return self.initial.replace("∅", "") + self.final + self.tone


def variants():
    with urlopen(f"{OPENCC}/STCharacters.txt", timeout=20) as response:
        return {key: values.split() for key, values in (line.split("\t") for line in response.read().decode("utf-8").splitlines())}


def get_history():
    history = defaultdict(set)
    for row in Q.b1.build_zhonggu():
        rhyme = row["yun"]
        if rhyme not in Q.YUN_SHE:
            continue
        opening = Q.canon_kh(row["init"], row["deng"], rhyme, row["tone"], row["cn"], row["kaihe"])
        opening = "中立" if rhyme in NEUTRAL else {"開": "开", "合": "合", "": "无标"}[opening]
        history[row["char"]].add(Position(row["init"], rhyme, row["deng"], opening, row["tone"], row["qingzhuo"]))
    return history


def read_ipa(text):
    clean = unicodedata.normalize("NFC", text.strip())
    clean = re.sub(r"[（(][\u3400-\u9fff]+[）)]$", "", clean)
    match = TONED.fullmatch(clean)
    if not match:
        return []
    segment, tone = match.groups()
    alternate = re.fullmatch(r"([^()]+)\(([^()]+)\)", segment)
    segments = alternate.groups() if alternate else [segment]
    readings = []
    for sound in segments:
        if not IPA.fullmatch(sound):
            return []
        initial, final = "∅", sound
        for old, new in INITIALS:
            if sound.startswith(old) and len(sound) > len(old):
                initial, final = new, sound[len(old):]
                break
        if final.endswith("h"):
            final = final[:-1] + "ʔ"
        readings.append(Reading(initial, final, tone))
    return readings


def expected_tone(pos):
    clear = pos.voicing in ("全清", "次清")
    if pos.tone == "平":
        return "¹" if clear else "²"
    if pos.tone == "上":
        return "⁴" if pos.voicing == "全濁" else "³"
    if pos.tone == "去":
        return "⁵"
    return "⁷" if clear else "⁸"


def collect(variants_by_char=None):
    if variants_by_char is None:
        variants_by_char = variants()
    history = get_history()
    strict = set()
    extended = set()
    audit = []
    counts = Counter()
    source_chars = set()
    unique_source_readings = set()
    with SOURCE.open(encoding="utf-8-sig", newline="") as fp:
        for row in csv.DictReader(fp, delimiter="\t"):
            if not row["文读"].strip():
                continue
            char = row["字头"]
            source_chars.add(char)
            possible = defaultdict(set)
            forms = {char, unicodedata.normalize("NFKC", char), *variants_by_char.get(char, [])}
            for form in forms:
                for pos in history.get(form, ()):
                    possible[pos].add(form)
            for token in re.split("[，、,]", row["文读"]):
                token = token.strip()
                raw_key = (char, token)
                if raw_key in unique_source_readings:
                    continue
                unique_source_readings.add(raw_key)
                readings = read_ipa(token)
                if not readings:
                    counts["未解析"] += 1
                    audit.append((char, token, "", "未解析", "", "", ""))
                    continue
                for reading in readings:
                    pos = None
                    if len(possible) == 1:
                        pos = next(iter(possible))
                        category = "单一地位"
                    elif not possible:
                        category = "未找到廣韻字头"
                    else:
                        narrowed = [item for item in possible if expected_tone(item) == reading.tone]
                        if len(narrowed) == 1:
                            pos = narrowed[0]
                            category = "按调筛得"
                        else:
                            category = "多地位待核"
                    chosen_char = min(possible[pos]) if pos else ""
                    if pos:
                        if category == "单一地位":
                            strict.add((chosen_char, pos, reading))
                        else:
                            extended.add((chosen_char, pos, reading))
                    counts[category] += 1
                    audit.append((char, token, reading.display(), category, chosen_char,
                                  pos.display() if pos else "", "；".join(item.display() for item in sorted(possible))))
    return strict, extended - strict, audit, counts, source_chars


def examples(pairs, limit=3):
    rank = {char: index for index, char in enumerate(dict.fromkeys(PRIORITY))}
    seen = set()
    result = []
    for char, _, reading in sorted(pairs, key=lambda item: (rank.get(item[0], len(rank)), item[0], item[2])):
        if char in seen:
            continue
        seen.add(char)
        result.append(f"{char} {reading.display()}")
        if len(result) == limit:
            break
    return "、".join(result)


def rhyme_tables(strict, extended):
    by_she = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    uncertain = defaultdict(set)
    for pair in strict:
        char, pos, reading = pair
        by_she[pos.she][(pos.rhyme, pos.grade, pos.opening, pos.checked)][reading.final].append(pair)
    for char, pos, reading in extended:
        uncertain[pos.she].add(char)
    order = {rhyme: index for index, rhyme in enumerate(Q.YUN)}
    result = []
    for she in dict.fromkeys(Q.YUN_SHE.values()):
        cells = by_she[she]
        number = len({char for finals in cells.values() for pairs in finals.values() for char, _, _ in pairs})
        result.extend([f"### {she}摄", "",
                       f"单一地位样本 {number} 字，另有 {len(uncertain[she])} 字通过声调辅助配对。", "",
                       "| 中古条件 | 今韵与例字 | 可辨认的声组分化 |",
                       "|---|---|---|"])
        def sort_cell(item):
            rhyme, grade, opening, checked = item
            return (order[rhyme], "一二三四".index(grade), opening, "舒入".index(checked))
        for rhyme, grade, opening, checked in sorted(cells, key=sort_cell):
            finals = cells[rhyme, grade, opening, checked]
            order_finals = sorted(finals, key=lambda final: (-len({pair[0] for pair in finals[final]}), final))
            by_group = defaultdict(lambda: defaultdict(set))
            ranks = []
            for final in order_finals:
                pairs = finals[final]
                count = len({char for char, _, _ in pairs})
                ranks.append(f"**{final}**（{count}字）{examples(pairs, 2)}")
                for char, pos, reading in pairs:
                    by_group[pos.group][reading.final].add(char)
            splits = []
            if len(order_finals) > 1:
                for group, values in sorted(by_group.items(), key=lambda item: list(GROUP_NAMES).index(item[0])):
                    n_chars = len(set().union(*values.values()))
                    if n_chars < 2:
                        continue
                    ranks_group = "、".join(f"{f} {len(chars)}" for f, chars in
                                           sorted(values.items(), key=lambda item: (-len(item[1]), item[0])))
                    splits.append(f"{GROUP_NAMES[group]} {ranks_group}")
            result.append(f"| {rhyme}{grade}·{opening}·{checked} | {'<br>'.join(ranks)} | {'<br>'.join(splits) or '—'} |")
        result.append("")
    return result


def totals_by_initial(strict):
    values = defaultdict(lambda: defaultdict(set))
    for char, pos, reading in strict:
        values[pos.initial][reading.initial].add(char)
    return values


def rhyme_name_counts(strict):
    out = defaultdict(set)
    for char, pos, reading in strict:
        out[pos.she].add(pos.rhyme)
    return out


def rhyme_stability(strict, extended):
    def distributions(pairs):
        groups = defaultdict(lambda: defaultdict(set))
        for char, pos, reading in pairs:
            key = pos.rhyme, pos.grade, pos.opening, pos.checked
            groups[key][reading.final].add(char)
        return groups

    core = distributions(strict)
    all_pairs = distributions(strict | extended)
    stable = eligible = 0
    for key, finals in core.items():
        if len(set().union(*finals.values())) < 5:
            continue
        high = max(map(len, finals.values()))
        winners = {final for final, chars in finals.items() if len(chars) == high}
        if len(winners) != 1:
            continue
        eligible += 1
        broadened = all_pairs[key]
        high = max(map(len, broadened.values()))
        stable += winners == {final for final, chars in broadened.items() if len(chars) == high}
    return stable, eligible


def make_report(strict, extended, counts, source_chars):
    chars = {item[0] for item in strict}
    more_chars = {item[0] for item in extended} - chars
    tone = defaultdict(Counter)
    tone_pairs = defaultdict(list)
    for pair in strict:
        char, pos, reading = pair
        tone[pos.tone, pos.voicing][reading.tone] += 1
        if expected_tone(pos) != reading.tone:
            tone_pairs[pos.tone, pos.voicing].append(pair)
    fit = sum(expected_tone(pos) == reading.tone for _, pos, reading in strict)
    stable, eligible = rhyme_stability(strict, extended)
    text = [
        "# 泉州文读历史归派",
        "",
        "本篇用《闽南方言大词典》电子版单字注音的泉州栏重做归派。表中的例字和归派取自同一批记录。",
        "",
        "## 一、材料与取例",
        "",
        f"泉州注音按竖杠分文白，无竖杠的归作文读，明标「俗」的另列。文读栏共 {len(source_chars):,} 个原表字头，两种字形可同时出现在原表。中古地位取《廣韻》电子字表和反切表。与《廣韻》对字时兼查 OpenCC 的简转繁单字候选，保留一简多繁的可能。 [《廣韻》及反切资料](https://github.com/nk2028/tshet-uinh-data) · [OpenCC 单字表](https://github.com/BYVoid/OpenCC/blob/ver.1.1.9/data/dictionary/STCharacters.txt)",
        "",
        f"正文只统计中古声母、韵、等、呼和声调均可唯一确定的字。同一《廣韻》字头同一地位、同一今读只计一次，得 **{len(chars):,} 字、{len(strict):,} 条配对**。多地位字须用第五节所列的声调对应筛到唯一地位才能纳入补充样本，净增 {len(extended):,} 条、其中新增 {len(more_chars):,} 字。声调统计只使用未按今调筛选的单一地位样本。",
        "",
        f"配对明细保留原字头、原标音和各中古候选。按原字头及读音统计，另有 {counts['未找到廣韻字头']:,} 个读音未配到字头、{counts['多地位待核']:,} 个仍有多个候选、{counts['未解析']:,} 项缺调号或格式不明。IPA 统一记送气符号，音节末的 h 记作 ʔ。本次提取的泉州文读只见去声调号 ⁵，本文把中古清、浊两类去声合计。 [古今配对明细](../data/comparison/泉州文读_廣韻配对.tsv)",
        "",
        "## 二、主要归派",
        "",
        "**江摄的两大支都扩大了。** 江二等开合中立。舒声有 10 字见 aŋ、4 字见 ɔŋ，入声有 9 字见 ak、6 字见 ɔk，另有「捉」iɔk。入声的見组 3 字都读 ak，知组多读 ɔk。「學」hak⁸ 与旧字汇一致。「腔」则有资料差异，大词典列 kʰaŋ¹，汉字音典泉州表明标文读 kʰiaŋ¹，另收 kʰaŋ¹ 用于「耳腔」。 [汉字音典「腔」两读](../data/comparison/MCPDict_泉州.tsv)",
        "",
        "**通、臻、山三摄的等第、开合分化清楚。** 東一舒 34 字见 ɔŋ，入 13 字见 ɔk。東三的幫组仍用这一对韵母，知组、章组多用 iɔŋ、iɔk。真三开以 in、it 为主，合口是 un、ut。仙三、先四开口多 ian、iat，仙三合口多 uan、uat。",
        "",
        "**声组能解释同韵分流。** 陽三开舒见 iɔŋ 60 字，莊组 9 字都读 ɔŋ。魚三开舒见 ɯ 37 字，莊组 8 字都读 ɔ。梗摄以舒 iŋ、入 iak 为主，庚三开莊组另见 ŋ，清开入也见「石」sit⁸ 一类的 it。",
        "",
        "**声母归并有主次。** 定母以 t 为主（76 字），另有 tʰ（27 字）。知母以 t 为主（28 字），另有 ts（9 字）。幫、滂、並在三等轻唇韵中分别有 28、16、24 字读 h，同一条件下明母 30 字均读 b。",
        "",
        f"把按调筛得的多地位字加入后，在单一地位样本至少有五字、且原先只有一个最常见韵母的 {eligible} 个条件格中，有 {stable} 个格子的首位读法保持不变。这里的条件格按韵、等、呼和舒入分。",
        "",
        "## 三、声母",
        "",
        "括号内为不同《廣韻》字头数。一个字可有两个文读，故同一行各项字数可能重叠。",
        "",
        "| 中古母 | 今声母与字数 |",
        "|---|---|",
    ]
    for initial, values in sorted(totals_by_initial(strict).items(), key=lambda item: (list(GROUP_NAMES).index(Q.shengzu(item[0])), item[0])):
        sounds = "、".join(f"{sound}（{len(heads)}）" for sound, heads in
                           sorted(values.items(), key=lambda item: (-len(item[1]), item[0])))
        text.append(f"| {initial} | {sounds} |")
    missing = sorted(Q.norm_mou(mother) for mother in Q.b1.QINGZHUO
                     if mother != "微" and Q.norm_mou(mother) not in totals_by_initial(strict))
    if missing:
        text.extend(["", f"单一地位样本未见{'、'.join(missing)}母。"])
    text.extend(["", "## 四、十六摄逐韵", "",
                 "各行分韵、等、开合和舒入。音韵描述的「東入」相当于原书屋韵等促声韵目。東、冬、鍾、江、模、尤、侯记作开合中立。其他韵按古音地位归开合，唇音用该韵默认呼。",
                 "",
                 "今韵后的括号计不同字头，多读字可在同一行不同韵母下重复计入。声组栏只写同一条件下可比较的分组，各组至少两字。缺例条件可回查配对明细，单例和少数读法随表保留。", ""])
    text.extend(rhyme_tables(strict, extended))
    text.extend(["## 五、声调", "",
                 f"单一地位样本共有 {len(strict):,} 条。按下列通常对应核对，有 {fit:,} 条（{fit/len(strict):.1%}）相符。其余按词典实录保留。", "",
                 "| 中古四声 | 中古清浊 | 泉州调号及配对数 | 其他调类的例字 |",
                 "|---|---|---|---|"])
    for t in "平上去入":
        for voice in ("全清", "次清", "全濁", "次濁"):
            counts_here = tone[t, voice]
            if not counts_here:
                continue
            dest = "、".join(f"{TONE_NAMES[a]} {a}（{n}）" for a, n in
                            sorted(counts_here.items(), key=lambda item: (-item[1], item[0])))
            text.append(f"| {t} | {voice} | {dest} | {examples(tone_pairs[t,voice], 3) or '—'} |")
    text.extend(["", "多地位字辅助配对所用的通常对应为平声清阴浊阳，上声全浊归阳上、其余归阴上，去声合为一类，入声清阴浊阳。这个筛选条件只用于扩展样本。同形异词、读音所属词例和两份字汇的记录差异，仍须逐字核对。", ""])
    return "\n".join(text)


def main():
    strict, extended, audit, counts, source_chars = collect()
    assert len(source_chars) == 4626
    assert {position.she for _, position, _ in strict} == set(Q.YUN_SHE.values())
    with AUDIT.open("w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp, delimiter="\t")
        writer.writerow(("原表字头", "原标音", "规范化泉州文读", "配对状态", "廣韻字头", "采用地位", "中古地位候选"))
        writer.writerows(audit)
    REPORT.write_text(make_report(strict, extended, counts, source_chars), encoding="utf-8")
    print("原表文读字头", len(source_chars), "配对状态", dict(counts))
    print("单一地位", len(strict), "补充配对", len(extended))
    print("各摄所见中古韵数", {she: len(rhymes) for she, rhymes in rhyme_name_counts(strict).items()})


if __name__ == "__main__":
    main()
