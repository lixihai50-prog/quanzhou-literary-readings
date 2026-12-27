# -*- coding: utf-8 -*-
"""
stage3_build_web.py  —  阶段三：由 rules_model_v2.json 生成网页版推导器

产出:
  1) quanzhou_scheme.js   —— 仿 TshetUinh 推導方案（可直接载入 nk2028 官方推导器）
  2) quanzhou_deriver.html —— 自包含网页应用（离线可用），供直接使用

运行:
  python stage3_build_web.py
  python stage3_build_web.py --model model/rules_model_dictionary.json --scheme-output web/quanzhou_dictionary_scheme.js
"""
import argparse
import json, os, importlib.util
from pathlib import Path

from render_readable_scheme import render

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.path.dirname(HERE), "data", "processed")
ROOT = Path(HERE).parent
parser = argparse.ArgumentParser(description="生成切韵音系推导器方案")
parser.add_argument("--model", type=Path, help="从指定的规则表生成独立 JS 方案")
parser.add_argument("--scheme-output", type=Path, help="指定 JS 方案的输出路径，只生成方案")
args = parser.parse_args()

# ---- 复用 build_step1.py 的 韻目 表, 避免重复维护 ----
spec = importlib.util.spec_from_file_location("b1", os.path.join(HERE, "build_step1.py"))
b1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(b1)
YUN, YUN_DENG, QINGZHUO = b1.YUN, b1.YUN_DENG, b1.QINGZHUO

# 平聲韻目 = 韻目本名（舉平以賅上去入），共 61 個
YUN_LIST = ["東","冬","鍾","江","支","脂","之","微","魚","虞","模","齊","佳","皆","夬","灰","咍",
            "祭","泰","廢","真","諄","臻","文","殷","欣","魂","痕","元","寒","桓","刪","山","先",
            "仙","蕭","宵","肴","豪","歌","戈","麻","陽","唐","庚","耕","清","青","蒸","登",
            "尤","侯","幽","侵","覃","談","鹽","添","咸","銜","嚴","凡"]
# 多等之韻（等由音韻地位給出，不取默認）
MULTI_DENG = {"東": ["一","三"], "戈": ["一","三"], "麻": ["二","三"], "庚": ["二","三"]}

YUN_SHE  = {b: YUN[b][0] for b in YUN_LIST}
YUN_SE   = {b: YUN[b][1] for b in YUN_LIST}          # 開 / 合 / 開合
YUN_DENG_DEF = {b: YUN_DENG[b] for b in YUN_LIST}
YUN_DENG_SET = {b: MULTI_DENG.get(b, [YUN_DENG[b]]) for b in YUN_LIST}

# 三十六/切韻 41 母（TshetUinh 用「羣」「孃」，本模型用「群」「娘」）
MOU = list("幫滂並明端透定泥知徹澄娘見溪群疑精清從心邪莊初崇生俟章昌船書常影曉匣云以來日")
MOU_ACCEPT = MOU + ["羣", "孃"]
INIT_ALIAS = {"羣": "群", "孃": "娘", "云": "云(喻三)", "以": "以(喻四)"}   # TshetUinh母 -> 模型鍵

# 輕唇特徵韻目（h- 是否生效由模型表決定；目前覆蓋幫、滂、並）
QINGCHUN_YUN = ["東","董","送","屋","鍾","腫","用","燭","微","尾","未","虞","麌","遇",
                "廢","文","吻","問","物","元","阮","願","月","陽","養","漾","藥",
                "凡","范","梵","乏"]

with (args.model or ROOT / "model" / "rules_model_v2.json").open(encoding="utf-8") as fh:
    MODEL = json.load(fh)

INIT_THR = MODEL["meta"]["init_thresholds"]
YUN_THR = MODEL["meta"]["yun_thresholds"]

# 全局兜底（最粗一級所有項的加權眾數），供 JS 端與 Python 端一致使用
def _global_of(levels, field):
    import collections
    c = collections.Counter()
    for k, v in levels[-1].items():
        c[v[0]] += v[1]
    return c.most_common(1)[0][0] if c else ""

INIT_GLOBAL = _global_of(MODEL["init_levels"], "init")
YUN_GLOBAL = _global_of(MODEL["yun_levels"], "yun")

# 只保留网页需要的部分（含层级表与元信息，供「規則模型」面板展示）
MODEL_WEB = {
    "meta": MODEL["meta"],
    "tone_rule": MODEL["tone_rule"],
    "init_levels": MODEL["init_levels"],
    "yun_levels": MODEL["yun_levels"],
    "init_thresholds": INIT_THR,
    "yun_thresholds": YUN_THR,
    "init_global": INIT_GLOBAL,
    "yun_global": YUN_GLOBAL,
    "yun_coverage_levels": MODEL.get("yun_coverage_levels", {}),
}

YUN_ALL      = {k: [v[0], v[1]] for k, v in YUN.items()}   # 全部 206 韻目 -> [攝, 呼]
YUN_DENG_ALL = dict(YUN_DENG)                              # 全部 206 韻目 -> 等

TABLES = {
    "YUN_LIST": YUN_LIST, "YUN_SHE": YUN_SHE, "YUN_SE": YUN_SE,
    "YUN_DENG_DEF": YUN_DENG_DEF, "YUN_DENG_SET": YUN_DENG_SET,
    "YUN_ALL": YUN_ALL, "YUN_DENG_ALL": YUN_DENG_ALL,
    "MOU": MOU, "MOU_ACCEPT": MOU_ACCEPT, "INIT_ALIAS": INIT_ALIAS,
    "QINGZHUO": QINGZHUO, "MULTI_DENG": MULTI_DENG,
    "QINGCHUN_YUN": QINGCHUN_YUN,
}

# 泉州府城話參考調值（通行記音，僅供參考；模型只推導調類）
def _tone_keys(d):
    """同时提供繁体与简体键。

    模型（rules_model.json）的调类值是简体（阴平…阳入），而历史上这些
    显示表用繁体键，导致 TONE_NO[调类] 取不到值、调号上标丢失。
    """
    out = {}
    for k, v in d.items():
        out[k] = v
        out[k.replace("陰", "阴").replace("陽", "阳")] = v
    return out

TONE_VALUE = _tone_keys({"陰平": "33", "陽平": "24", "陰上": "55", "陽上": "22",
                         "陰去": "41", "陽去": "31", "陰入": "4", "陽入": "23"})
TONE_NO = _tone_keys({"陰平": "1", "陽平": "2", "陰上": "3", "陽上": "4",
                      "陰去": "5", "陽去": "6", "陰入": "7", "陽入": "8"})
SUP = {"1": "\u00b9", "2": "\u00b2", "3": "\u00b3", "4": "\u2074",
       "5": "\u2075", "6": "\u2076", "7": "\u2077", "8": "\u2078"}

J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))

# ============================================================================
# 1) TshetUinh 風格推導方案
# ============================================================================
# 交付方案只需生效規則。支撐數/閾值在生成時篩選，避免在函式體內重算。
def _active(levels, thresholds):
    return [{k: value for k, (value, n) in level.items() if n >= threshold}
            for level, threshold in zip(levels, thresholds)]

_INIT = _active(MODEL["init_levels"], INIT_THR)
_YUN = _active(MODEL["yun_levels"], YUN_THR)
assert len(_INIT) == 4, "聲母層級改變，請更新方案模板"
assert len(_YUN) == 8, "韻母層級改變，請更新方案模板"
_TONE_SUP = {key: SUP[TONE_NO[value]] for key, value in MODEL["tone_rule"].items()}
_YUN_META = {yun: [YUN_SE[yun], YUN_SHE[yun]] for yun in YUN_LIST}
_GROUPS = [
    ["幫滂並明", "唇"], ["端透定泥", "舌頭"], ["知徹澄娘", "舌上"],
    ["來", "半舌"], ["精清從心邪", "齒頭"], ["莊初崇生俟", "正齒二"],
    ["章昌船書常", "正齒三"], ["日", "半齒"], ["見溪群疑", "牙"],
    ["影云以", "喉影"], ["曉匣", "喉曉"],
]

SCHEME = r"""/* __TITLE__：將本函式體貼入 TshetUinh Deriver 的「方案」編輯器。
 * 聲母按母、平仄與輕唇逐級回退。韻母按韻、等、呼、舒入與聲組逐級回退。
 * 調號依中古調與清濁。
 */
if (!音韻地位) return []; // 方案設定模式

const 母別名 = __INIT_ALIAS__;
const 韻資料 = __YUN_META__;       // 韻 -> [預設呼, 攝]
const 輕唇韻 = __QINGCHUN_YUN__;
const 聲組 = __GROUPS__;
const 調號 = __TONE_SUP__;         // 聲調|清濁 -> 上標調號
const 聲母規則 = __INIT_RULES__;
const 韻規則 = __YUN_RULES__;     // 已按支撐數篩選，從細到粗

const 母 = 母別名[音韻地位.母] || 音韻地位.母;
const 基母 = 母.split('(')[0];
const 韻 = 音韻地位.韻, 等 = 音韻地位.等 || '';
const [預設呼, 攝] = 韻資料[韻] || ['', '?'];
const 唇音 = '幫滂並明'.includes(基母);
const 呼 = !唇音 && ['開', '合'].includes(音韻地位.呼)
  ? 音韻地位.呼 : (['開', '合'].includes(預設呼) ? 預設呼 : '');
const 舒入 = 音韻地位.聲 === '入' ? '入' : '舒';
const 平仄 = 音韻地位.聲 === '平' ? '平' : '仄';
const 輕 = 唇音 && 等 === '三' && 輕唇韻.includes(韻) ? '1' : '0';
const 分組 = 聲組.find(([members]) => members.includes(基母));
const 組 = 分組 ? 分組[1] : '?';

const 母鍵 = [[母, 平仄, 輕], [母, 平仄], [母, 輕], [母]];
let 聲母 = __INIT_GLOBAL__;
for (let i = 0; i < 聲母規則.length; i++) {
  const hit = 聲母規則[i][母鍵[i].join('|')];
  if (hit !== undefined) { 聲母 = hit; break; }
}
const 韻鍵 = [
  [韻, 等, 呼, 舒入, 組], [韻, 等, 呼, 舒入], [韻, 呼, 舒入],
  [攝, 等, 呼, 舒入, 組], [攝, 等, 呼, 舒入], [攝, 呼, 舒入],
  [攝, 舒入], [攝],
];
let 韻母 = __YUN_GLOBAL__;
for (let i = 0; i < 韻規則.length; i++) {
  const hit = 韻規則[i][韻鍵[i].join('|')];
  if (hit !== undefined) { 韻母 = hit; break; }
}
return 聲母 + 韻母 + (調號[音韻地位.聲 + '|' + (音韻地位.清濁 || '')] || '');
"""
SCHEME = (SCHEME
  .replace("__TITLE__", "泉州文讀（大詞典候選規則）" if args.model else "泉州文讀 v2")
  .replace("__INIT_ALIAS__", J(INIT_ALIAS))
  .replace("__YUN_META__", J(_YUN_META))
  .replace("__QINGCHUN_YUN__", J(QINGCHUN_YUN))
  .replace("__GROUPS__", J(_GROUPS))
  .replace("__TONE_SUP__", J(_TONE_SUP))
  .replace("__INIT_RULES__", J(_INIT))
  .replace("__YUN_RULES__", J(_YUN))
  .replace("__INIT_GLOBAL__", J(INIT_GLOBAL))
  .replace("__YUN_GLOBAL__", J(YUN_GLOBAL))
)
if args.model:
    dictionary = args.model.stem == "rules_model_dictionary"
    title = "泉州文讀（大詞典）" if dictionary else "泉州文讀"
    SCHEME = render(title, _INIT, _YUN, _TONE_SUP, INIT_GLOBAL, YUN_GLOBAL,
                    _YUN_META, QINGCHUN_YUN, _GROUPS, INIT_ALIAS,
                    source="《閩南方言大詞典》泉州文讀資料" if dictionary else None)

scheme_name = f"{args.model.stem}_scheme.js" if args.model else "quanzhou_scheme.js"
scheme_path = args.scheme_output or ROOT / "web" / scheme_name
scheme_path.write_text(SCHEME, encoding="utf-8")
print("wrote", scheme_path, scheme_path.stat().st_size, "bytes")
if args.model or args.scheme_output:
    raise SystemExit(0)

with (ROOT / "model" / "stage2_metrics_v2.json").open(encoding="utf-8") as fh:
    METRICS = json.load(fh)

# ============================================================================
# 2) 网页应用
# ============================================================================
HTML = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>泉州文讀推導器 · 中古音 → 泉州方言文讀音</title>
<style>
:root{
  --bg:#f7f8fa; --panel:#ffffff; --ink:#1f2430; --ink2:#5b6472; --ink3:#8b95a3;
  --line:#e3e7ee; --line2:#eef1f6;
  --acc:#2f6feb; --acc-bg:#eaf1ff;
  --ok:#1a7f52; --ok-bg:#e8f6ef;
  --warn:#9a6b00; --warn-bg:#fdf4e3;
  --err:#c0392b; --err-bg:#fdecea;
  --mono:"SF Mono",ui-monospace,Menlo,Consolas,"Cascadia Mono",monospace;
  --han:"Songti SC","Noto Serif CJK SC","Source Han Serif SC",serif;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font:14px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;}
.wrap{max-width:1220px;margin:0 auto;padding:22px 20px 60px}
header{margin-bottom:18px}
h1{font-size:22px;margin:0 0 4px;letter-spacing:.5px}
h1 .ver{font-size:12px;font-weight:400;color:var(--ink3);letter-spacing:0;margin-left:6px}
.sub{margin:0;color:var(--ink2);font-size:13.5px}
.badges{margin-top:9px;display:flex;gap:8px;flex-wrap:wrap}
.badge{font-size:11.5px;padding:2px 9px;border-radius:20px;background:var(--acc-bg);color:var(--acc);border:1px solid #d5e3ff}
.badge.gray{background:#f0f2f6;color:var(--ink2);border-color:var(--line)}
.badge.ok{background:var(--ok-bg);color:var(--ok);border-color:#cbeadb}
.grid{display:grid;grid-template-columns:minmax(320px,1fr) minmax(420px,1.35fr);gap:16px;align-items:start}
@media(max-width:900px){.grid{grid-template-columns:1fr}}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:15px 16px;margin-bottom:16px;
  box-shadow:0 1px 2px rgba(20,30,50,.03)}
.panel h2{font-size:14px;margin:0 0 10px;letter-spacing:.3px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.panel h2 .stat{font-weight:400;font-size:12px;color:var(--ink3);letter-spacing:0}
textarea{width:100%;min-height:186px;resize:vertical;padding:10px 11px;border:1px solid var(--line);
  border-radius:8px;font:13px/1.7 var(--mono);color:var(--ink);background:#fcfdff;outline:none}
textarea:focus{border-color:#b9cdf7;box-shadow:0 0 0 3px var(--acc-bg)}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;align-items:center}
button{font:13px inherit;padding:6px 14px;border-radius:8px;border:1px solid var(--line);
  background:#fff;color:var(--ink);cursor:pointer;transition:.12s}
button:hover{border-color:#c8d3e4;background:#fafbfe}
button.primary{background:var(--acc);border-color:var(--acc);color:#fff}
button.primary:hover{background:#2560d4}
button:disabled{opacity:.5;cursor:default}
.opts{margin-top:10px;display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--ink2)}
.opts label{display:flex;align-items:center;gap:5px;cursor:pointer}
details{margin-top:11px;font-size:12.5px;color:var(--ink2)}
details summary{cursor:pointer;color:var(--acc);outline:none}
details .body{margin-top:8px;padding:10px 12px;background:#fafbfe;border:1px solid var(--line2);border-radius:8px}
code{font:12px var(--mono);background:#f1f3f8;padding:1px 5px;border-radius:4px}
.tablewrap{max-height:520px;overflow:auto;border:1px solid var(--line);border-radius:9px}
table{border-collapse:collapse;width:100%;font-size:12.5px}
th,td{padding:6px 9px;text-align:left;border-bottom:1px solid var(--line2);white-space:nowrap}
th{position:sticky;top:0;background:#f4f6fa;color:var(--ink2);font-weight:600;z-index:1}
tbody tr:hover{background:#fafcff}
td.c{font-family:var(--han);font-size:15px;text-align:center}
td.ipa{font-family:var(--mono);font-size:13px;color:#12386f}
td.ipa b{color:var(--acc);font-weight:600}
.tag{font-size:11px;padding:1px 7px;border-radius:20px;border:1px solid var(--line);color:var(--ink2);background:#f7f8fb}
.tag.cond{background:var(--ok-bg);color:var(--ok);border-color:#cbeadb}
.tag.base{background:var(--acc-bg);color:var(--acc);border-color:#d5e3ff}
.tag.fb{background:var(--warn-bg);color:var(--warn);border-color:#f0e0bd}
.tag.err{background:var(--err-bg);color:var(--err);border-color:#f5cdc7}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:11px}
.tabs button{padding:5px 12px;font-size:12.5px}
.tabs button.on{background:var(--acc-bg);border-color:#c9dbfd;color:var(--acc);font-weight:600}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(112px,1fr));gap:10px;margin-bottom:4px}
.metric{background:#fafbfe;border:1px solid var(--line2);border-radius:9px;padding:9px 11px}
.metric .k{font-size:11.5px;color:var(--ink3)}
.metric .v{font-size:19px;font-weight:600;color:var(--ink);font-variant-numeric:tabular-nums}
.metric .v small{font-size:12px;font-weight:400;color:var(--ink3)}
.metric.hl .v{color:var(--acc)}
.note{font-size:12px;color:var(--ink3);margin-top:9px;line-height:1.7}
.empty{color:var(--ink3);font-size:12.5px;padding:26px 4px;text-align:center}
.foot{margin-top:26px;font-size:12px;color:var(--ink3);line-height:1.8}
.foot b{color:var(--ink2)}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>泉州文讀推導器<span class="ver">v1.0 · 規則歸納模型</span></h1>
    <p class="sub">中古音韻地位（《切韻》/《廣韻》音系）<span style="color:#b6bdc8"> → </span>現代泉州方言<b>文讀音</b>（IPA）</p>
    <div class="badges">
      <span class="badge" id="libBadge">內建解析器</span>
      <span class="badge gray">規則歸納 · 非黑箱</span>
      <span class="badge gray">訓練樣本 5,845 條 / 3,817 字</span>
    </div>
  </header>

  <main class="grid">
    <section class="panel">
      <h2>輸入音韻地位</h2>
      <textarea id="input" spellcheck="false" placeholder="每行一條音韻地位，例如：&#10;見開三陽平&#10;端一東去&#10;幫合三B支上&#10;凍 端一東去&#10;心 三 陽 宕 平 開 全清"></textarea>
      <div class="row">
        <button id="btnRun" class="primary">推導</button>
        <button id="btnSample">載入示例</button>
        <button id="btnClear">清空</button>
      </div>
      <div class="opts">
        <label><input type="checkbox" id="optTone"> 顯示參考調值</label>
        <label><input type="checkbox" id="optRule" checked> 顯示規則來源</label>
        <label><input type="checkbox" id="optCtx" checked> 顯示攝/等/呼</label>
      </div>
      <details>
        <summary>輸入格式說明</summary>
        <div class="body">
          <p style="margin:0 0 6px"><b>① 通用型（推薦，同 nk2028 推導器）：</b><br>
          <code>母 ＋ 呼? ＋ 等? ＋ 類? ＋ 韻 ＋ 聲調</code><br>
          例：<code>見開三陽平</code> · <code>幫三C凡入</code> · <code>羣開三A支平</code> · <code>影開二銜入</code><br>
          呼可省（開合中立韻自動補），等可省（固定等之韻自動補），類可省。</p>
          <p style="margin:0 0 6px"><b>② 帶字型：</b><code>字 音韻地位</code>，例：<code>凍 端一東去</code></p>
          <p style="margin:0 0 6px"><b>③ 七欄型（本專案腳本格式）：</b><code>聲母 等 韻目 攝 聲調 開合 清濁</code><br>
          例：<code>見 三 陽 宕 平 開 全清</code></p>
          <p style="margin:0"><b>④ 純字：</b>只寫一個漢字（如 <code>凍</code>），若該字在《廣韻》數據中，自動取其全部音韻地位。</p>
        </div>
      </details>
    </section>

    <section class="panel">
      <h2>推導結果 <span class="stat" id="stat"></span></h2>
      <div class="tablewrap"><table id="out">
        <thead><tr>
          <th>字</th><th>音韻地位</th><th class="ctxcol">中古（攝·等·呼）</th><th>清濁</th>
          <th>聲母</th><th>韻母</th><th>聲調</th><th>泉州文讀</th><th class="rulecol">來源</th>
        </tr></thead>
        <tbody></tbody>
      </table></div>
      <div class="row">
        <button id="btnCopy">複製結果</button>
        <button id="btnCsv">下載 CSV</button>
        <button id="btnAll">匯出全部音節</button>
        <button id="btnRules" style="margin-left:auto">規則模型 ▾</button>
      </div>
      <div class="note">聲母／韻母為 IPA；聲調為泉州調類（1陰平 2陽平 3陰上 4陽上 5陰去 6陽去 7陰入 8陽入）。
        「來源」標示該讀音由哪一層規則得出：<span class="tag cond">cond</span> 五音條件變體 ›
        <span class="tag base">base</span> （攝·等·呼·舒入）基準 › <span class="tag fb">fallback</span> 攝／全局兜底。</div>
    </section>
  </main>

  <section class="panel" id="rulesPanel">
    <h2>規則模型 <span class="stat">由 aligned_train.csv 歸納；括號內為支持度</span></h2>
    <div class="tabs">
      <button data-tab="metric" class="on">指標</button>
      <button data-tab="tone">聲調規則</button>
      <button data-tab="init">聲母規則（4 級回退）</button>
      <button data-tab="yun">韻母規則（8 級回退）</button>
      <button data-tab="cond">層級與覆蓋</button>
    </div>
    <div id="rulesBody"></div>
  </section>

  <div class="foot">
    <b>模型來源</b>　中古音韻地位取自 <code>FelisNivalis/qieyun-data</code> 的《廣韻》；泉州輸出側取自
    <code>MCPDict 漢字音典</code>「泉州」同音字彙，依 <code>=</code>（文讀）／<code>-</code>（白讀）標記區分。<br>
    <b>推導方式</b>　聲調＝(中古聲調 × 清濁) 規則（對齊資料先按此篩選）；聲母＝四級回退，幫、滂、並的三等輕唇韻目 → h，明母仍取 b；
    韻母＝(韻目,等,呼,舒入,十一聲組) 起、逐級放寬至 (攝) 的八級回退。<br>
    <b>提示</b>　本模型只給出「應該的」文讀主讀音；泉州文讀存在一詞多讀，罕用字、白讀層、後起字不在覆蓋範圍。
  </div>
</div>

<script>
/* ======================= 內嵌模型（由 stage3_build_web.py 生成） ======================= */
const MODEL   = __MODEL__;
const METRICS = __METRICS__;
const T = __TABLES__;
const TONE_VALUE = __TONE_VALUE__;
const TONE_NO    = __TONE_NO__;
const SUP        = __SUP__;
const GY_TABLE   = __GY_TABLE__;   /* 字 -> 音韻地位列表（純字查詢用） */

/* ======================= 音韻地位 解析 ======================= */
const SHENG = "平上去入";
const isHan = c => /[\u3400-\u9fff\uf900-\ufaff]/.test(c);

/* 把一段音韻地位字串拆成六要素 */
function parseZY(s){
  s = (s||"").replace(/\s+/g,"");
  if (!s) return null;
  const tone = s.slice(-1);
  if (SHENG.indexOf(tone) < 0) return null;
  let mou="", hu="", deng="", lei="", yun="", sawHe=false;
  for (let i=0; i<s.length-1; i++){
    const ch = s[i];
    if (i===0 && T.MOU_ACCEPT.indexOf(ch) >= 0){ mou = ch; continue; }
    if (ch==="開"){ hu = "開"; continue; }
    if (ch==="合"){ hu = "合"; sawHe = true; continue; }
    if ("一二三四".indexOf(ch)>=0){ deng = ch; continue; }
    if ("ABC".indexOf(ch)>=0){ lei = ch; continue; }
    if (T.YUN_ALL[ch]){ yun = ch; continue; }
    return null;
  }
  if (!yun && sawHe){ yun = "合"; hu = ""; }   /* 「合」韻（覃入）之別解 */
  if (!mou || !yun) return null;
  return {mou, hu, deng, lei, yun, tone};
}

/* 七欄型：聲母 等 韻目 攝 聲調 開合 清濁 */
const QZ_SET = ["全清","次清","全濁","次濁"];
function parse7(tok){
  if (tok.length!==7) return null;
  const [a,b,c,d,e,f,g] = tok;
  if (T.MOU_ACCEPT.indexOf(a)<0) return null;
  if ("一二三四".indexOf(b)<0) return null;
  if (!T.YUN_ALL[c]) return null;
  if (SHENG.indexOf(e)<0) return null;
  if (f!=="開"&&f!=="合"&&f!=="開合") return null;
  if (QZ_SET.indexOf(g)<0) return null;
  return {mou:a, hu:(f==="開合"?"":f), deng:b, lei:"", yun:c, tone:e, _qz:g, _she:d};
}

/* 韻目 -> [攝, 呼]（含全部 206 韻目） */
function yunInfo(yun){
  const a = T.YUN_ALL[yun];
  if (a) return a;
  return [T.YUN_SHE[yun] || "?", T.YUN_SE[yun] || "開"];
}

/* 補齊缺項：攝/等/呼/清濁 */
function normalize(p){
  const yun = p.yun;
  const yi = yunInfo(yun);
  const she = p._she || yi[0];
  const seT = yi[1];
  let deng = p.deng;
  if (!deng) deng = T.YUN_DENG_ALL[yun] || T.YUN_DENG_DEF[yun] || "三";
  const kh = canonKh(p.mou, p.hu, yun);                          // 规范呼（可能为空串）
  const hu = p.hu || ((seT==="開"||seT==="合") ? seT : "開");      // 显示用
  const qz = p._qz || T.QINGZHUO[T.INIT_ALIAS[p.mou] || p.mou] || T.QINGZHUO[p.mou] || "";
  return {she, deng, hu, kh, qz, yun, tone:p.tone, mou:p.mou, lei:p.lei};
}
function alias(m){ return T.INIT_ALIAS[m] || m; }

/* 十一分聲組（與 qz_model.shengzu 一致） */
function shengzu(init){
  const b = init.split("(")[0];
  if ("幫滂並明".indexOf(b)>=0) return "唇";
  if ("端透定泥".indexOf(b)>=0) return "舌頭";
  if ("知徹澄娘".indexOf(b)>=0) return "舌上";
  if (b==="來") return "半舌";
  if ("精清從心邪".indexOf(b)>=0) return "齒頭";
  if ("莊初崇生俟".indexOf(b)>=0) return "正齒二";
  if ("章昌船書常".indexOf(b)>=0) return "正齒三";
  if (b==="日") return "半齒";
  if ("見溪群疑".indexOf(b)>=0) return "牙";
  if ("影云以".indexOf(b)>=0) return "喉影";
  if ("曉匣".indexOf(b)>=0) return "喉曉";
  return "?";
}
function isLipMou(m){ const b = alias(m).split("(")[0]; return "幫滂並明".indexOf(b)>=0; }
function isQingchun(m, deng, yun){
  return isLipMou(m) && deng==="三" && T.QINGCHUN_YUN.indexOf(yun)>=0;
}
/* 呼 = 與 qz_model.canon_kh / 官方方案 完全一致：脣音一律按韻目默認呼 */
function canonKh(mou, hu, yun){
  if (!isLipMou(mou) && (hu==="開"||hu==="合")) return hu;
  const d = T.YUN_SE[yun];
  return (d==="開"||d==="合") ? d : "";
}
/* 层级回退查表 */
function lookup(TAB, THR, KEYS, f){
  for (let i=0;i<TAB.length;i++){
    const e = TAB[i][KEYS[i](f)];
    if (e && e[1] >= THR[i]) return {v:e[0], lvl:i};
  }
  return null;
}
const INIT_KF = [ f => f.init+"|"+f.pz+"|"+f.lip, f => f.init+"|"+f.pz,
                  f => f.init+"|"+f.lip, f => f.init ];
const YUN_KF  = [ f => [f.yun,f.deng,f.kh,f.sr,f.sz].join("|"),
                  f => [f.yun,f.deng,f.kh,f.sr].join("|"),
                  f => [f.yun,f.kh,f.sr].join("|"),
                  f => [f.she,f.deng,f.kh,f.sr,f.sz].join("|"),
                  f => [f.she,f.deng,f.kh,f.sr].join("|"),
                  f => [f.she,f.kh,f.sr].join("|"),
                  f => [f.she,f.sr].join("|"),
                  f => f.she ];

/* ======================= 推導核心（與 derive.py / 官方方案一致） ======================= */
function derive(p){
  const n = normalize(p);
  const tone = MODEL.tone_rule[n.tone + "|" + n.qz] || "";
  const IF = {init:alias(n.mou), pz:(n.tone==="平"?"平":"仄"),
              lip:isQingchun(n.mou, n.deng, n.yun)?"1":"0"};
  const YF = {yun:n.yun, deng:n.deng, kh:n.kh, sr:(n.tone==="入"?"入":"舒"),
              sz:shengzu(alias(n.mou)), she:n.she};
  const ri = lookup(MODEL.init_levels, MODEL.init_thresholds, INIT_KF, IF);
  const ry = lookup(MODEL.yun_levels,  MODEL.yun_thresholds,  YUN_KF,  YF);
  const initial = ri ? ri.v : MODEL.init_global;
  const yunmu   = ry ? ry.v : MODEL.yun_global;
  const rule = "init L" + (ri?ri.lvl+1:"全局") + " / yun L" + (ry?ry.lvl+1:"全局");
  return {n, initial, yunmu, tone, rule, syllable: initial + yunmu};
}

/* ======================= 行輸入 -> 一或多條音韻地位 ======================= */
function parseLine(line){
  const raw = line.trim();
  if (!raw || raw.startsWith("#") || raw.startsWith("//")) return [];
  const out = [];
  // ③ 七欄型
  let tok = raw.split(/\s+/);
  if (tok.length===7){ const p = parse7(tok); if (p) return [{p, char:"", src:raw}]; }
  // ② 帶字型：字 + 音韻地位
  if (tok.length>=2 && tok[0].length===1 && isHan(tok[0])){
    const p = parseZY(tok.slice(1).join(""));
    if (p) return [{p, char:tok[0], src:raw}];
  }
  // ① 純音韻地位
  const p = parseZY(raw);
  if (p) return [{p, char:"", src:raw}];
  // ④ 純漢字：查《廣韻》表
  if (raw.length===1 && isHan(raw)){
    const list = GY_TABLE[raw];
    if (list) return list.map(z => {
      const q = parseZY(z);
      return q ? {p:q, char:raw, src:z} : null;
    }).filter(Boolean);
    return [{err:"《廣韻》數據中無此字（或無音韻地位）", src:raw}];
  }
  return [{err:"無法解析音韻地位", src:raw}];
}

/* ======================= 渲染 ======================= */
const $ = id => document.getElementById(id);
let LAST = [];

function run(){
  const lines = $("input").value.split(/\n/);
  const rows = [];
  lines.forEach(line => parseLine(line).forEach(r => rows.push(r)));
  LAST = rows;
  const tb = $("out").querySelector("tbody");
  tb.innerHTML = "";
  if (!rows.length){ tb.innerHTML = '<tr><td colspan="9" class="empty">請在上方輸入音韻地位，然後點「推導」</td></tr>';
    $("stat").textContent=""; return; }
  let ok=0;
  rows.forEach(r=>{
    const tr = document.createElement("tr");
    if (r.err){
      tr.innerHTML = `<td class="c">${r.src&&r.src.length===1?r.src:""}</td>
        <td colspan="8"><span class="tag err">錯誤</span> ${r.err}　<code>${escapeHtml(r.src)}</code></td>`;
      tb.appendChild(tr); return;
    }
    const d = derive(r.p);
    ok++;
    const zw = d.syllable + (SUP[TONE_NO[d.tone]]||"");
    tr.innerHTML =
      `<td class="c">${escapeHtml(r.char||"")}</td>` +
      `<td><code>${escapeHtml(descrOf(r.p))}</code></td>` +
      `<td class="ctxcol">${d.n.she}·${d.n.deng}等·${d.n.hu}口</td>` +
      `<td>${d.n.qz||"—"}</td>` +
      `<td class="ipa"><b>${d.initial||"∅"}</b></td>` +
      `<td class="ipa">${d.yunmu}</td>` +
      `<td>${d.tone}${$("optTone").checked?" <small style='color:#8b95a3'>"+TONE_VALUE[d.tone]+"</small>":""}</td>` +
      `<td class="ipa" style="font-size:14px"><b>${zw}</b></td>` +
      `<td class="rulecol">${tagOf(d.rule)}</td>`;
    tb.appendChild(tr);
  });
  let nGlobal=0, nDeep=0;
  rows.filter(r=>!r.err).forEach(r=>{
    const rl = derive(r.p).rule;
    if (/全局/.test(rl)) nGlobal++; else nDeep++;
  });
  $("stat").innerHTML = `共 ${rows.length} 條（成功 ${ok}）· 命中細層規則 <b>${nDeep}</b> · 走全局兜底 <b>${nGlobal}</b>`;
}
function descrOf(p){
  let s = p.mou + (p.hu||"") + (p.deng||"") + (p.lei||"") + p.yun + p.tone;
  return s;
}
function tagOf(rule){
  return `<span class="tag base" style="font-family:var(--mono);font-size:11px">${rule}</span>`;
}
function escapeHtml(s){ return String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }

/* ======================= 示例 / 匯出 ======================= */
const SAMPLE = [
 "# 通用型：母＋呼?＋等?＋類?＋韻＋聲調",
 "見開三陽平", "端一東去", "幫合三B支上", "影開二銜入", "羣開三A支平", "精四先去",
 "透一東平", "匣開四青入", "心開三陽平", "以開三魚平", "明合三文平", "幫三C凡入",
 "# 帶字型",
 "凍 端一東去", "風 幫三東平", "學 匣開二江入", "百 幫開二庚入",
 "# 七欄型（本專案腳本格式）",
 "見 三 陽 宕 平 開 全清", "端 一 東 通 去 合 全清",
 "# 純字型（查《廣韻》：一個字可有多條音韻地位）",
 "凍", "學", "行"
];

function loadSample(){ $("input").value = SAMPLE.join("\n"); run(); }

function copyResults(){
  const lines = [];
  LAST.forEach(r=>{
    if (r.err){ lines.push(r.src + "\tERROR\t" + r.err); return; }
    const d = derive(r.p);
    lines.push([r.char, descrOf(r.p), r.src, d.n.she, d.n.deng, d.n.hu, d.n.qz,
                d.initial, d.yunmu, d.tone, d.syllable].join("\t"));
  });
  const txt = lines.join("\n");
  const btn = $("btnCopy"), old = btn.textContent;
  const done = ()=>{ btn.textContent="已複製 ✓"; setTimeout(()=>btn.textContent=old,1200); };
  if (navigator.clipboard && navigator.clipboard.writeText)
    navigator.clipboard.writeText(txt).then(done, done);
  else done();
  return txt;
}
function dl(name, text){
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text],{type:"text/csv;charset=utf-8"}));
  a.download = name; a.click(); URL.revokeObjectURL(a.href);
}
function downloadCsv(){
  const head = ["字","音韻地位","輸入","攝","等","呼","清濁","聲母IPA","韻母IPA","聲調","泉州文讀"].join(",");
  const rows = [head];
  LAST.forEach(r=>{
    if (r.err){ rows.push([r.src,"ERROR","","","","","","","","",r.err].join(",")); return; }
    const d = derive(r.p);
    rows.push([r.char, descrOf(r.p), r.src, d.n.she, d.n.deng, d.n.hu, d.n.qz,
               d.initial, d.yunmu, d.tone, d.syllable].map(x=>String(x).includes(",")?`"${x}"`:x).join(","));
  });
  dl("quanzhou_derivation.csv", "\ufeff"+rows.join("\n"));
}
function exportAllSyllables(){
  const lines = [];
  T.YUN_LIST.forEach(yun=>{
    const dengs = T.YUN_DENG_SET[yun], se = T.YUN_SE[yun];
    const hus = (se==="開合") ? ["開","合"] : [se];
    hus.forEach(hu=>dengs.forEach(deng=>{
      T.MOU.forEach(mou=>{
        SHENG.split("").forEach(tone=>{
          lines.push(mou + hu + deng + yun + tone);
        });
      });
    }));
  });
  $("input").value = lines.join("\n");
  run();
  window.scrollTo({top:0,behavior:"smooth"});
}

/* ======================= 規則模型面板 ======================= */
function renderRules(tab){
  const b = $("rulesBody");
  const meta = MODEL.meta || {};
  if (tab==="metric"){
    const w = METRICS["文读"], a = METRICS["ALL"], z = METRICS["主读音"];
    b.innerHTML = `
      <div class="metrics">
        <div class="metric hl"><div class="k">文讀整讀準確率</div><div class="v">${w.exact}<small>%</small></div></div>
        <div class="metric"><div class="k">文讀聲母</div><div class="v">${w.init}<small>%</small></div></div>
        <div class="metric"><div class="k">文讀韻母</div><div class="v">${w.yun}<small>%</small></div></div>
        <div class="metric"><div class="k">文讀聲調</div><div class="v">${w.tone}<small>%</small></div></div>
        <div class="metric"><div class="k">全樣本整讀</div><div class="v">${a.exact}<small>%</small></div></div>
        <div class="metric"><div class="k">全樣本聲母</div><div class="v">${a.init}<small>%</small></div></div>
        <div class="metric"><div class="k">全樣本韻母</div><div class="v">${a.yun}<small>%</small></div></div>
        <div class="metric"><div class="k">樣本（文讀/全量）</div><div class="v">${w.n}<small>/${a.n}</small></div></div>
      </div>
      <div class="note">
        <b>評估方式</b>　按<b>字</b>做 5 折交叉驗證（同一字不會同時出現在訓練與測試），
        <code>aligned_v2.csv</code> 共 ${meta.n_rows} 條 / ${meta.n_chars} 字。<br>
        <b>「文讀」基準</b>　只計字頭音典中明確標 <code>=</code> 的文讀樣本（${w.n} 條）；<br>
        <b>「全樣本」</b>　含未標記的主讀音（其中一部分是白讀層），故整讀率較低是預期現象。<br>
        <b>「主讀音」</b>　${z.n} 條 · 整讀 ${z.exact}% · 聲母 ${z.init}% · 韻母 ${z.yun}%。<br>
        <b>聲調指標</b>　對齊時先按中古調與清濁的預期調類篩選，所以 100% 不是未篩選資料的獨立驗證。
      </div>`;
    return;
  }
  if (tab==="tone"){
    const order = ["平","上","去","入"], qz = ["全清","次清","全濁","次濁"];
    let h = `<table><thead><tr><th>中古聲調</th><th>聲母清濁</th><th>泉州調類</th><th>調值*</th></tr></thead><tbody>`;
    order.forEach(t=>qz.forEach(q=>{
      const k = t+"|"+q, v = MODEL.tone_rule[k];
      h += `<tr><td>${t}聲</td><td>${q}</td><td class="ipa"><b>${v||"—"}</b></td><td>${v?TONE_VALUE[v]:"—"}</td></tr>`;
    }));
    h += `</tbody></table><div class="note">* 調值為泉州府城話通行記音，僅供參考；模型只推導調類。<br>
      對齊語料先按這 16 格預期調類篩選，因此表內結果不能獨立證明未篩選資料無例外。</div>`;
    b.innerHTML = h; return;
  }
  if (tab==="init"){
    const names = meta.init_level_names || [];
    let h = "";
    MODEL.init_levels.forEach((lv,i)=>{
      const rows = Object.entries(lv).sort((a,b)=>b[1][1]-a[1][1]);
      h += `<div style="margin:10px 0 4px;font-weight:600">L${i+1}　<span style="font-weight:400;color:#8b95a3;font-size:12px">鍵＝${names[i]||""}　（門檻 ${MODEL.init_thresholds[i]}，${rows.length} 條）</span></div>`;
      if (!rows.length){ h += `<div class="note">（本級已被約簡掉，無冗餘條目）</div>`; return; }
      h += `<table><thead><tr><th>鍵</th><th>泉州聲母</th><th>支撐</th></tr></thead><tbody>`;
      rows.forEach(([k,v])=>{
        const p = k.split("|");
        const lab = p.length===3 ? `${p[0]} · ${p[1]}聲 · ${p[2]==="1"?"輕唇":"重唇"}`
                  : p.length===2 ? `${p[0]} · ${p[1]==="1"||p[1]==="0"?(p[1]==="1"?"輕唇":"非輕唇"):p[1]+"聲"}`
                  : p[0];
        h += `<tr><td>${lab}</td><td class="ipa"><b>${v[0]}</b></td><td>${v[1]}</td></tr>`;
      });
      h += `</tbody></table>`;
    });
    h += `<div class="note">L1 的七條覆蓋包括六條輕唇規則：<b>幫、滂、並 → h</b>
      （三等輕唇韻；風 hɔŋ、法 huat）；明母仍取默認 b。另有崇母非輕唇仄聲 → ts；其餘落到 L4 的每母默認值。
      全局兜底＝${MODEL.init_global}。</div>`;
    b.innerHTML = h; return;
  }
  if (tab==="yun"){
    const names = meta.yun_level_names || [];
    let h = "";
    MODEL.yun_levels.forEach((lv,i)=>{
      const rows = Object.entries(lv).sort((a,b)=>b[1][1]-a[1][1]);
      h += `<div style="margin:10px 0 4px;font-weight:600">L${i+1}　<span style="font-weight:400;color:#8b95a3;font-size:12px">鍵＝${names[i]||""}　（門檻 ${MODEL.yun_thresholds[i]}，${rows.length} 條）</span></div>`;
      if (!rows.length){ h += `<div class="note">（本級已被約簡掉，無冗餘條目）</div>`; return; }
      h += `<table><thead><tr><th>鍵</th><th>韻母</th><th>支撐</th></tr></thead><tbody>`;
      rows.forEach(([k,v])=>{
        h += `<tr><td style="font-family:var(--mono);font-size:12px">${k.replace(/\|/g," · ")||"（空）"}</td>
          <td class="ipa"><b>${v[0]}</b></td><td>${v[1]}</td></tr>`;
      });
      h += `</tbody></table>`;
    });
    h += `<div class="note">八級回退：越靠前越具體，取第一個「支撐數 ≥ 門檻」的層級。
      <code>呼</code>欄為空＝該音韻地位開合中立（脣音一律取韻目默認呼）。全局兜底＝${MODEL.yun_global}。</div>`;
    b.innerHTML = h; return;
  }
  if (tab==="cond"){
    const cov = meta.yun_coverage_levels || MODEL.yun_coverage_levels || {};
    const order = ["L1","L2","L3","L4","L5","L6","L7","L8","global"];
    const names = meta.yun_level_names || [];
    let h = `<div class="note">韻母規則在官方推導器全部 <b>3,804</b> 個切韻音節上的生效層級分佈
      （數值為命中該層級的音節數）：</div>
      <table><thead><tr><th>生效層級</th><th>鍵形式</th><th>音節數</th></tr></thead><tbody>`;
    order.forEach(l=>{
      if (cov[l]==null) return;
      const i = l==="global" ? -1 : parseInt(l.slice(1))-1;
      h += `<tr><td>${l==="global"?"全局兜底":l}</td><td style="font-family:var(--mono);font-size:12px">${i>=0?(names[i]||""):"—"}</td><td>${cov[l]}</td></tr>`;
    });
    h += `</tbody></table>
      <div class="note"><b>資料與口徑</b>　中古音韻地位取自 <code>FelisNivalis/qieyun-data</code>《廣韻》；
      泉州側取自 <code>MCPDict 漢字音典</code>「泉州」同音字彙，依 <code>=</code>／<code>-</code> 標記區分文讀／白讀。<br>
      <b>已剔除</b>　白讀樣本（${(meta.dropped_bai!=null?meta.dropped_bai:"—")}）不參與文讀規則歸納。<br>
      <b>不覆蓋</b>　罕用字、後起字、一詞多文讀中的非眾數變體。</div>`;
    b.innerHTML = h; return;
  }
}
document.querySelectorAll(".tabs button").forEach(btn=>{
  btn.addEventListener("click", ()=>{
    document.querySelectorAll(".tabs button").forEach(x=>x.classList.remove("on"));
    btn.classList.add("on");
    renderRules(btn.dataset.tab);
  });
});
$("btnRules").addEventListener("click", ()=>{
  $("rulesPanel").scrollIntoView({behavior:"smooth"});
});

/* ======================= 事件 ======================= */
$("btnRun").addEventListener("click", run);
$("btnSample").addEventListener("click", loadSample);
$("btnClear").addEventListener("click", ()=>{ $("input").value=""; run(); });
$("btnCopy").addEventListener("click", copyResults);
$("btnCsv").addEventListener("click", downloadCsv);
$("btnAll").addEventListener("click", exportAllSyllables);
$("input").addEventListener("keydown", e=>{ if((e.ctrlKey||e.metaKey)&&e.key==="Enter") run(); });
["optTone","optCtx"].forEach(id=>$(id).addEventListener("change", ()=>{
  document.querySelectorAll(".ctxcol").forEach(el=>el.style.display = $("optCtx").checked?"":"none");
  run();
}));
$("optRule").addEventListener("change", ()=>{
  document.querySelectorAll(".rulecol").forEach(el=>el.style.display = $("optRule").checked?"":"none");
});
document.querySelectorAll(".ctxcol").forEach(el=>el.style.display="");
renderRules("metric");
loadSample();

/* 可選：若聯網可得 TshetUinh.js，用其校驗/顯示正規描述 */
(function(){
  const s = document.createElement("script");
  s.src = "https://cdn.jsdelivr.net/npm/tshet-uinh@0.15.4";
  s.onload = ()=>{
    try{
      const t = (window.TshetUinh && (window.TshetUinh.version||window.TshetUinh.VERSION)) || "";
      $("libBadge").textContent = "已接入 TshetUinh.js" + (t?(" v"+t):"");
      $("libBadge").className = "badge ok";
    }catch(e){}
  };
  s.onerror = ()=>{ $("libBadge").textContent = "內建解析器（離線）"; };
  document.head.appendChild(s);
})();
</script>
</body>
</html>
"""

# 純字 -> 音韻地位列表（取 zhonggu_status.csv，供「純字型」輸入使用）
GY_TABLE = {}
gy_path = os.path.join(D, "zhonggu_status.csv")
if os.path.exists(gy_path):
    import csv as _csv
    seen = {}
    with open(gy_path, encoding="utf-8") as fh:
        for row in _csv.DictReader(fh):
            c = row["char"]
            # 重構 通用型描述：母 + 呼 + 等 + 韻 + 調
            d = row["init"] + (row["kaihe"] if row["kaihe"] in ("開", "合") else "") \
                + row["deng"] + row["yun"] + row["tone"]
            d = d.replace("云(喻三)", "云").replace("以(喻四)", "以").replace("群", "羣")
            seen.setdefault(c, set()).add(d)
    GY_TABLE = {c: sorted(v) for c, v in seen.items()}

HTML = (HTML
  .replace("__MODEL__", J(MODEL_WEB))
  .replace("__METRICS__", J(METRICS))
  .replace("__TABLES__", J(TABLES))
  .replace("__TONE_VALUE__", J(TONE_VALUE))
  .replace("__TONE_NO__", J(TONE_NO))
  .replace("__SUP__", J(SUP))
  .replace("__GY_TABLE__", J(GY_TABLE))
)

html_path = os.path.join(os.path.dirname(HERE), "web", "quanzhou_deriver.html")
with open(html_path, "w", encoding="utf-8") as fh:
    fh.write(HTML)
print("wrote quanzhou_deriver.html", os.path.getsize(html_path), "bytes")
print("GY_TABLE chars:", len(GY_TABLE))
