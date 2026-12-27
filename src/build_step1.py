# -*- coding: utf-8 -*-
"""Step 1 builder: 廣韻 字頭覈校前 + 最簡描述 -> per-character 中古音韵地位,
Writes data/processed/zhonggu_status.csv.  (A legacy v1 alignment block at the end is
kept for provenance and silently skipped when its v1 input is absent.)
"""
import csv, os

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")

# 韻目 -> 攝, 開合  (complete 廣韻 206 韻目; '開合' = varying, resolved by desc when present)
# format: 韻目: (攝, '開'|'合'|'開合')
YUN = {
 # 通
 "東":("通","合"),"董":("通","合"),"送":("通","合"),"屋":("通","合"),
 "冬":("通","合"),"宋":("通","合"),"沃":("通","合"),
 "鍾":("通","合"),"腫":("通","合"),"用":("通","合"),"燭":("通","合"),
 # 江
 "江":("江","開"),"講":("江","開"),"絳":("江","開"),"覺":("江","開"),
 # 止
 "支":("止","開合"),"紙":("止","開合"),"寘":("止","開合"),
 "脂":("止","開合"),"旨":("止","開合"),"至":("止","開合"),
 "之":("止","開"),"止":("止","開"),"志":("止","開"),
 "微":("止","開合"),"尾":("止","開合"),"未":("止","開合"),
 # 遇
 "魚":("遇","開"),"語":("遇","開"),"御":("遇","開"),
 "虞":("遇","合"),"麌":("遇","合"),"遇":("遇","合"),
 "模":("遇","合"),"姥":("遇","合"),"暮":("遇","合"),
 # 蟹
 "齊":("蟹","開合"),"薺":("蟹","開合"),"霽":("蟹","開合"),
 "佳":("蟹","開合"),"蟹":("蟹","開合"),"卦":("蟹","開合"),
 "皆":("蟹","開合"),"駭":("蟹","開合"),"怪":("蟹","開合"),
 "夬":("蟹","合"),"廢":("蟹","開合"),"祭":("蟹","開合"),"泰":("蟹","開合"),
 "灰":("蟹","合"),"賄":("蟹","合"),"隊":("蟹","合"),
 "咍":("蟹","開"),"海":("蟹","開"),"代":("蟹","開"),
 # 臻
 "真":("臻","開合"),"軫":("臻","開合"),"震":("臻","開合"),
 "諄":("臻","合"),"準":("臻","合"),"稕":("臻","合"),
 "臻":("臻","開"),"龀":("臻","開"),
 "文":("臻","合"),"吻":("臻","合"),"問":("臻","合"),
 "殷":("臻","開"),"隱":("臻","開"),"焮":("臻","開"),
 "魂":("臻","合"),"混":("臻","合"),"慁":("臻","合"),
 "痕":("臻","開"),"很":("臻","開"),"恨":("臻","開"),
 "欣":("臻","開"),
 # 山
 "元":("山","開合"),"阮":("山","開合"),"願":("山","開合"),
 "寒":("山","開"),"旱":("山","開"),"翰":("山","開"),
 "桓":("山","合"),"緩":("山","合"),"換":("山","合"),
 "刪":("山","開合"),"潸":("山","開合"),"諫":("山","開合"),
 "山":("山","開合"),"產":("山","開合"),"襇":("山","開合"),
 "先":("山","開合"),"銑":("山","開合"),"霰":("山","開合"),
 "仙":("山","開合"),"獮":("山","開合"),"線":("山","開合"),
 # 效
 "蕭":("效","開"),"篠":("效","開"),"嘯":("效","開"),
 "宵":("效","開"),"小":("效","開"),"笑":("效","開"),
 "肴":("效","開"),"巧":("效","開"),"效":("效","開"),
 "豪":("效","開"),"晧":("效","開"),"號":("效","開"),
 # 果
 "歌":("果","開"),"哿":("果","開"),"箇":("果","開"),
 "戈":("果","開合"),"果":("果","開合"),"過":("果","開合"),
 # 假
 "麻":("假","開合"),"馬":("假","開合"),"禡":("假","開合"),
 # 宕
 "陽":("宕","開合"),"養":("宕","開合"),"漾":("宕","開合"),"藥":("宕","開合"),
 "唐":("宕","開合"),"蕩":("宕","開合"),"宕":("宕","開合"),"鐸":("宕","開合"),
 # 梗
 "庚":("梗","開合"),"梗":("梗","開合"),"敬":("梗","開合"),"陌":("梗","開合"),
 "耕":("梗","開合"),"耿":("梗","開合"),"諍":("梗","開合"),"麥":("梗","開合"),
 "清":("梗","開合"),"靜":("梗","開合"),"勁":("梗","開合"),"昔":("梗","開合"),
 "青":("梗","開合"),"迥":("梗","開合"),"徑":("梗","開合"),"錫":("梗","開合"),
 # 曾
 "蒸":("曾","開合"),"拯":("曾","開合"),"證":("曾","開合"),"職":("曾","開合"),
 "登":("曾","開合"),"等":("曾","開合"),"嶝":("曾","開合"),"德":("曾","開合"),
 # 流
 "尤":("流","開"),"有":("流","開"),"宥":("流","開"),
 "侯":("流","開"),"厚":("流","開"),"候":("流","開"),
 "幽":("流","開"),"黝":("流","開"),"幼":("流","開"),
 # 深
 "侵":("深","開"),"寑":("深","開"),"沁":("深","開"),"緝":("深","開"),
 # 咸
 "覃":("咸","開"),"感":("咸","開"),"勘":("咸","開"),"合":("咸","開"),
 "談":("咸","開"),"敢":("咸","開"),"闞":("咸","開"),"盍":("咸","開"),
 "鹽":("咸","開"),"琰":("咸","開"),"豔":("咸","開"),"葉":("咸","開"),
 "添":("咸","開"),"忝":("咸","開"),"㮇":("咸","開"),"怗":("咸","開"),
 "咸":("咸","開"),"豏":("咸","開"),"陷":("咸","開"),"洽":("咸","開"),
 "銜":("咸","開"),"檻":("咸","開"),"鑑":("咸","開"),"狎":("咸","開"),
 "嚴":("咸","開"),"儼":("咸","開"),"釅":("咸","開"),"業":("咸","開"),
 "凡":("咸","合"),"范":("咸","合"),"梵":("咸","合"),"乏":("咸","合"),
}

# 韻目 -> 等 (default).  多等韻目(東董送屋/戈果過/麻馬禡/庚梗敬陌)由 最簡描述 中的
# 一/二/三/四 明示; 其余固定等之韻目(如 蕭=四、宵=三、肴=二、豪=一)描述中不写等, 故须此表回填.
YUN_DENG = {
 # 通
 "東":"一","董":"一","送":"一","屋":"一",
 "冬":"一","宋":"一","沃":"一",
 "鍾":"三","腫":"三","用":"三","燭":"三",
 # 江
 "江":"二","講":"二","絳":"二","覺":"二",
 # 止
 "支":"三","紙":"三","寘":"三", "脂":"三","旨":"三","至":"三",
 "之":"三","止":"三","志":"三", "微":"三","尾":"三","未":"三",
 # 遇
 "魚":"三","語":"三","御":"三", "虞":"三","麌":"三","遇":"三",
 "模":"一","姥":"一","暮":"一",
 # 蟹
 "齊":"四","薺":"四","霽":"四", "佳":"二","蟹":"二","卦":"二",
 "皆":"二","駭":"二","怪":"二", "夬":"二","廢":"三","祭":"三","泰":"一",
 "灰":"一","賄":"一","隊":"一", "咍":"一","海":"一","代":"一",
 # 臻
 "真":"三","軫":"三","震":"三", "諄":"三","準":"三","稕":"三",
 "臻":"三","龀":"三", "文":"三","吻":"三","問":"三",
 "殷":"三","隱":"三","焮":"三", "魂":"一","混":"一","慁":"一",
 "痕":"一","很":"一","恨":"一", "欣":"三",
 # 山
 "元":"三","阮":"三","願":"三", "寒":"一","旱":"一","翰":"一",
 "桓":"一","緩":"一","換":"一", "刪":"二","潸":"二","諫":"二",
 "山":"二","產":"二","襇":"二", "先":"四","銑":"四","霰":"四",
 "仙":"三","獮":"三","線":"三",
 # 效
 "蕭":"四","篠":"四","嘯":"四", "宵":"三","小":"三","笑":"三",
 "肴":"二","巧":"二","效":"二", "豪":"一","晧":"一","號":"一",
 # 果
 "歌":"一","哿":"一","箇":"一", "戈":"一","果":"一","過":"一",
 # 假
 "麻":"二","馬":"二","禡":"二",
 # 宕
 "陽":"三","養":"三","漾":"三","藥":"三", "唐":"一","蕩":"一","宕":"一","鐸":"一",
 # 梗
 "庚":"二","梗":"二","敬":"二","陌":"二", "耕":"二","耿":"二","諍":"二","麥":"二",
 "清":"三","靜":"三","勁":"三","昔":"三", "青":"四","迥":"四","徑":"四","錫":"四",
 # 曾
 "蒸":"三","拯":"三","證":"三","職":"三", "登":"一","等":"一","嶝":"一","德":"一",
 # 流
 "尤":"三","有":"三","宥":"三", "侯":"一","厚":"一","候":"一", "幽":"三","黝":"三","幼":"三",
 # 深
 "侵":"三","寑":"三","沁":"三","緝":"三",
 # 咸
 "覃":"一","感":"一","勘":"一","合":"一", "談":"一","敢":"一","闞":"一","盍":"一",
 "鹽":"三","琰":"三","豔":"三","葉":"三", "添":"四","忝":"四","㮇":"四","怗":"四",
 "咸":"二","豏":"二","陷":"二","洽":"二", "銜":"二","檻":"二","鑑":"二","狎":"二",
 "嚴":"三","儼":"三","釅":"三","業":"三", "凡":"三","范":"三","梵":"三","乏":"三",
}

QINGZHUO = {
 "見":"全清","溪":"次清","羣":"全濁","端":"全清","透":"次清","定":"全濁","泥":"次濁",
 "知":"全清","徹":"次清","澄":"全濁","孃":"次濁","幫":"全清","滂":"次清","並":"全濁","明":"次濁",
 "精":"全清","清":"次清","從":"全濁","心":"全清","邪":"全濁",
 "莊":"全清","初":"次清","崇":"全濁","生":"全清","俟":"全濁",
 "章":"全清","昌":"次清","船":"全濁","書":"全清","常":"全濁",
 "影":"全清","曉":"全清","匣":"全濁","云":"次濁","以":"次濁",
 "來":"次濁","日":"次濁","疑":"次濁","微":"次濁",
}
INIT_NORM = {"孃":"娘","羣":"群","云":"云(喻三)","以":"以(喻四)"}
# 韻目 異體字正規化
YUN_NORM = {"眞":"真"}

def shuru(t): return "入" if t == "入" else "舒"

def parse_zg(desc):
    if not desc: return None
    desc = desc.strip()
    if len(desc) < 2 or desc[-1] not in "平上去入": return None
    tone, yun, body = desc[-1], desc[-2], desc[:-2]
    if not body: return None
    init = body[0]; rest = body[1:]
    kaihe = "開" if "開" in rest else ("合" if "合" in rest else "")
    cn = "A" if "A" in rest else ("B" if "B" in rest else "")
    deng = ""
    for c in rest:
        if c in "一二三四": deng = c
    return init, kaihe, deng, cn, yun, tone

def build_status_fallback():
    """status table -> 開合, keyed by (init, yun, tone, deng, cn) for varying 韻目."""
    fb = {}
    with open(os.path.join(RAW, "反切音韻地位_廣韻反切音韻地位表.csv"), encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            p = parse_zg(row["被切字音韻描述們"])
            if not p: continue
            init, kh, deng, cn, yun, tone = p
            if kh:
                nd = "" if deng == "三" else deng
                fb[(init, yun, tone, nd, cn)] = kh
    return fb

def build_zhonggu():
    fb = build_status_fallback()
    rows = []
    with open(os.path.join(RAW, "guangyun.csv"), encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            char = row["字頭覈校前"].strip()
            p = parse_zg(row["最簡描述"])
            if not p or not char: continue
            init, kh, deng, cn, yun, tone = p
            yun = YUN_NORM.get(yun, yun)
            she, default_kh = YUN.get(yun, ("?", ""))
            if kh:
                kaihe_final = kh
            elif default_kh and default_kh != "開合":
                kaihe_final = default_kh
            else:
                nd = "" if deng == "三" else deng
                kaihe_final = fb.get((init, yun, tone, nd, cn), "開合")
            deng_final = deng if deng else YUN_DENG.get(yun, "三")
            qz = QINGZHUO.get(init, "?")
            init_std = INIT_NORM.get(init, init)
            rows.append(dict(char=char, xiaoyun=row["小韻號"].strip(), init=init_std,
                             deng=deng_final, yun=yun, she=she, tone=tone,
                             shuru=shuru(tone), kaihe=kaihe_final, qingzhuo=qz,
                             cn=cn, deng_src="desc" if deng else "韻目"))
    seen = set(); uniq = []
    for r in rows:
        k = (r["char"], r["xiaoyun"])
        if k in seen: continue
        seen.add(k); uniq.append(r)
    return uniq

def main():
    rows = build_zhonggu()
    print("中古 per-char rows:", len(rows), "unique chars:", len(set(r['char'] for r in rows)))
    print("bad she:", sum(1 for r in rows if r['she']=='?'),
          "bad qz:", sum(1 for r in rows if r['qingzhuo']=='?'),
          "unknown kaihe(開合):", sum(1 for r in rows if r['kaihe']=='開合'))

    cols = ["char","xiaoyun","init","deng","yun","she","tone","shuru","kaihe","qingzhuo","cn","deng_src"]
    with open(os.path.join(D, "zhonggu_status.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
        for r in rows: w.writerow({c: r[c] for c in cols})
    print("wrote zhonggu_status.csv")

    # ---- legacy v1 alignment ----
    # v2 起泉州读音改由 build_quanzhou_v2.py 解析；此段保留仅为存档，缺输入时直接跳过。
    inv = os.path.join(D, "quanzhou_wen_inventory.csv")
    if not os.path.exists(inv):
        print("skip legacy alignment:", inv, "not found")
        return
    q = []
    with open(inv, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            q.append(row)
    print("quanzhou entries:", len(q), "unique chars:", len(set(r['char'] for r in q)))

    # build 泉州 char -> list of (ipa, tone_label, type)
    qmap = {}
    for row in q:
        qmap.setdefault(row["char"], []).append((row["initial"], row["tone_label"], row["type"]))

    # align: for each 中古 char present in 泉州, attach 泉州 readings
    aligned = []
    for r in rows:
        c = r["char"]
        if c not in qmap: continue
        for (ipa, tlabel, typ) in qmap[c]:
            aligned.append({**r, "quan_ipa": ipa, "quan_tone": tlabel, "quan_type": typ})

    acols = ["char","xiaoyun","init","deng","yun","she","tone","shuru","kaihe","qingzhuo","cn",
             "quan_ipa","quan_tone","quan_type"]
    with open(os.path.join(D, "aligned_corpus.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=acols); w.writeheader()
        for a in aligned: w.writerow({c: a.get(c, "") for c in acols})
    print("aligned rows:", len(aligned),
          "chars in both:", len(set(a['char'] for a in aligned)))

if __name__ == "__main__":
    main()
