"""Render the active pronunciation rules as standalone JavaScript decisions."""

from collections import defaultdict
from functools import lru_cache
from itertools import product
import json


def js(value):
    return json.dumps(value, ensure_ascii=False)


def decision_tree(rows, dimensions):
    """Factor an ordered rule list's results without changing its precedence."""
    @lru_cache(maxsize=None)
    def split(rows, remaining):
        outputs = {output for _, output in rows}
        if len(outputs) == 1:
            return 1, next(iter(outputs))

        best = None
        for index in remaining:
            partitions = defaultdict(list)
            for features, output in rows:
                partitions[features[index]].append((features, output))
            if len(partitions) == 1:
                continue
            rest = tuple(i for i in remaining if i != index)
            branches = defaultdict(list)
            cost = 0
            for value, partition in partitions.items():
                size, child = split(tuple(partition), rest)
                if child not in branches:
                    cost += size
                branches[child].append(value)
            if len(branches) == 1:
                return cost, next(iter(branches))
            # Put the broadest branch last so it can be read as the default.
            ordered = sorted(branches.items(), key=lambda item: len(item[1]))
            candidate = cost + len(branches) - 1
            if best is None or candidate < best[0]:
                best = candidate, (dimensions[index], tuple(
                    (tuple(values), child) for child, values in ordered
                ))
        return best

    return split(tuple(rows), tuple(range(len(dimensions))))[1]


def condition_for(field, values):
    if len(values) != 1:
        return f"{js(values)}.includes({field})"
    value = values[0]
    if isinstance(value, bool):
        return field if value else f"!{field}"
    return f"{field} === {js(value)}"


def emit_decision(tree, indent, prefix=(), fallback=None):
    if isinstance(tree, str):
        if tree == fallback:
            return []
        condition = f'if ({" && ".join(prefix)}) ' if prefix else ""
        return [f"{indent}{condition}return {js(tree)};"]

    field, branches = tree
    default = branches[-1][1]
    lines = []
    for values, child in branches[:-1]:
        test = prefix + (condition_for(field, values),)
        if isinstance(child, str) or child[1][-1][1] == default:
            lines.extend(emit_decision(child, indent, test, default))
        else:
            lines.append(f'{indent}if ({" && ".join(test)}) {{')
            lines.extend(emit_decision(child, indent + "  "))
            lines.append(f"{indent}}}")
    if isinstance(default, str) or not prefix:
        lines.extend(emit_decision(default, indent, prefix, fallback))
    elif default != fallback:
        raise ValueError("Cannot omit a conditional branch's default")
    return lines


def lookup(levels, keys, default):
    for rules, key in zip(levels, keys, strict=True):
        match = rules.get("|".join(key))
        if match is not None:
            return match
    return default


def emit_cases(decisions):
    grouped = defaultdict(list)
    for label, tree in decisions:
        grouped[tree].append(label)
    for tree, labels in grouped.items():
        if isinstance(tree, str):
            cases = " ".join(f"case {js(label)}:" for label in labels)
            yield f"    {cases} return {js(tree)};"
            continue
        yield from (f"    case {js(label)}:" for label in labels)
        yield from emit_decision(tree, "      ")


def render(title, init_rules, yun_rules, tone_rules, init_default, yun_default,
           yun_meta, light_labial_rhymes, groups, aliases, source=None):
    lines = [
        f"/* {title}",
        *([f" * 據{source}整理。"] if source else []),
        " * 貼入切韻音系推導器即可使用。",
        " * 聲母按母分組，韻母按攝、韻排列。同一分支先讀特定條件，再讀最後的通則。",
        " * 規則由資料歸納。某韻細項無可用規則時，已將同韻或同攝的推導結果併入。",
        " */",
        "if (!音韻地位) return [];",
        "",
        "const { 韻, 等, 聲, 清濁 } = 音韻地位;",
        'const 母 = ({ 群: "羣", 娘: "孃" })[音韻地位.母] ?? 音韻地位.母;',
        "",
        "function 聲母規則() {",
        '  const 平仄 = 聲 === "平" ? "平" : "仄";',
        "  // 輕唇條件為三等兼屬以下韻目，僅於脣音各母的分支使用。",
        f'  const 輕唇 = 等 === "三" && {js("".join(y for y in light_labial_rhymes if y in yun_meta))}.includes(韻);',
        "  switch (母) {",
    ]
    reverse_alias = {value.split("(")[0]: key for key, value in aliases.items()}
    for members, group in groups:
        lines.append(f"    // {group}音")
        decisions = []
        for member in members:
            label = reverse_alias.get(member, member)
            key = aliases.get(label, label)
            rows = []
            for tone, light in product(("平", "仄"), (True, False)):
                effective = "1" if light and group == "唇" else "0"
                keys = [(key, tone, effective), (key, tone), (key, effective), (key,)]
                rows.append(((tone, light), lookup(init_rules, keys, init_default)))
            decisions.append((label, decision_tree(rows, ("平仄", "輕唇"))))
        lines.extend(emit_cases(decisions))
        lines.append("")
    lines.extend([
        f"    default: return {js(init_default)};",
        "  }",
        "}",
        "",
        "function 韻母規則() {",
        '  const 舒入 = 聲 === "入" ? "入" : "舒";',
        '  const 脣音 = "幫滂並明".includes(母);',
        "  // 脣音及音韻地位未標開合者，按韻目補呼。其餘沿用音韻地位的開合。",
    ])
    for call, label in (("開", "默認開口"), ("合", "默認合口")):
        rhymes = "".join(yun for yun, (default_call, _) in yun_meta.items() if default_call == call)
        lines.append(f"  const {label} = {js(rhymes)};")
    lines.extend([
        "  let 呼 = 音韻地位.呼;",
        '  if (脣音 || (呼 !== "開" && 呼 !== "合")) {',
        '    呼 = 默認開口.includes(韻) ? "開" : 默認合口.includes(韻) ? "合" : "";',
        "  }",
        "  // 聲組沿用歸派資料的分法，影、云、以與曉、匣分列。",
        "  const 聲組 = [",
        *(f"    [{js(''.join(reverse_alias.get(m, m) for m in members))}, {js(group)}],"
          for members, group in groups),
        '  ].find(([各母]) => 各母.includes(母))?.[1] ?? "?";',
        "",
        "  switch (韻) {",
    ])
    for she in "通江止遇蟹臻山效果假宕梗曾流深咸":
        lines.append(f"    // {she}攝")
        decisions = []
        for yun, (_, yun_she) in yun_meta.items():
            if yun_she != she:
                continue
            rows = []
            for form, call, grade, group in product(
                ("舒", "入"), ("開", "合", ""), "一二三四",
                tuple(group for _, group in groups) + ("?",),
            ):
                keys = [
                    (yun, grade, call, form, group), (yun, grade, call, form), (yun, call, form),
                    (she, grade, call, form, group), (she, grade, call, form), (she, call, form),
                    (she, form), (she,),
                ]
                rows.append(((form, call, grade, group), lookup(yun_rules, keys, yun_default)))
            decisions.append((yun, decision_tree(rows, ("舒入", "呼", "等", "聲組"))))
        lines.extend(emit_cases(decisions))
        lines.append("")
    lines.extend([
        f"    default: return {js(yun_default)};",
        "  }",
        "}",
        "",
        "function 聲調規則() {",
        "  const 清聲母 = 清濁 === \"全清\" || 清濁 === \"次清\";",
        '  if (!清濁) return "";',
        "  switch (聲) {",
    ])
    for tone, numbers in zip("平上去入", ("¹²", "³⁴", "⁵⁶", "⁷⁸"), strict=True):
        voicing = ("全清", "次清", "全濁", "次濁")
        outputs = tuple(tone_rules.get(f"{tone}|{value}", "") for value in voicing)
        yin, yang = numbers
        if outputs == (yin, yin, yang, yang):
            lines.append(f'    case "{tone}": return 清聲母 ? "{yin}" : "{yang}";')
        elif tone == "上" and outputs == (yin, yin, yang, yin):
            lines.append('    case "上": return 清濁 === "全濁" ? "⁴" : "³"; // 次濁歸陰上')
        else:
            rows = [((value,), output) for value, output in zip(voicing, outputs, strict=True)]
            lines.extend(emit_cases([(tone, decision_tree(rows, ("清濁",)))]))
    lines.extend([
        '    default: return "";',
        "  }",
        "}",
        "",
        "return 聲母規則() + 韻母規則() + 聲調規則();",
        "",
    ])
    return "\n".join(lines)
