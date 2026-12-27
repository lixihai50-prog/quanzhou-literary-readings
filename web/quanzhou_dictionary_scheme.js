/* 泉州文讀（大詞典）
 * 據《閩南方言大詞典》泉州文讀資料整理。
 * 貼入切韻音系推導器即可使用。
 * 聲母按母分組，韻母按攝、韻排列。同一分支先讀特定條件，再讀最後的通則。
 * 規則由資料歸納。某韻細項無可用規則時，已將同韻或同攝的推導結果併入。
 */
if (!音韻地位) return [];

const { 韻, 等, 聲, 清濁 } = 音韻地位;
const 母 = ({ 群: "羣", 娘: "孃" })[音韻地位.母] ?? 音韻地位.母;

function 聲母規則() {
  const 平仄 = 聲 === "平" ? "平" : "仄";
  // 輕唇條件為三等兼屬以下韻目，僅於脣音各母的分支使用。
  const 輕唇 = 等 === "三" && "東鍾微虞廢文元陽凡".includes(韻);
  switch (母) {
    // 唇音
    case "幫":
    case "並":
      if (輕唇) return "h";
      return "p";
    case "滂":
      if (輕唇) return "h";
      return "pʰ";
    case "明": return "b";

    // 舌頭音
    case "端": case "定": return "t";
    case "透": return "tʰ";
    case "泥": return "l";

    // 舌上音
    case "知": case "澄": return "t";
    case "徹": return "tʰ";
    case "孃": return "l";

    // 半舌音
    case "來": return "l";

    // 齒頭音
    case "精": case "從": return "ts";
    case "清": return "tsʰ";
    case "心": case "邪": return "s";

    // 正齒二音
    case "莊": return "ts";
    case "初": return "tsʰ";
    case "崇":
      if (平仄 === "平") return "tsʰ";
      return "ts";
    case "生": case "俟": return "s";

    // 正齒三音
    case "章": return "ts";
    case "昌": return "tsʰ";
    case "船": case "書": case "常": return "s";

    // 半齒音
    case "日": return "l";

    // 牙音
    case "見": case "羣": return "k";
    case "溪": return "kʰ";
    case "疑": return "ɡ";

    // 喉影音
    case "影": case "云": case "以": return "∅";

    // 喉曉音
    case "曉": case "匣": return "h";

    default: return "s";
  }
}

function 韻母規則() {
  const 舒入 = 聲 === "入" ? "入" : "舒";
  const 脣音 = "幫滂並明".includes(母);
  // 脣音及音韻地位未標開合者，按韻目補呼。其餘沿用音韻地位的開合。
  const 默認開口 = "江之魚咍臻殷欣痕寒蕭宵肴豪歌尤侯幽侵覃談鹽添咸銜嚴";
  const 默認合口 = "東冬鍾虞模夬灰諄文魂桓凡";
  let 呼 = 音韻地位.呼;
  if (脣音 || (呼 !== "開" && 呼 !== "合")) {
    呼 = 默認開口.includes(韻) ? "開" : 默認合口.includes(韻) ? "合" : "";
  }
  // 聲組沿用歸派資料的分法，影、云、以與曉、匣分列。
  const 聲組 = [
    ["幫滂並明", "唇"],
    ["端透定泥", "舌頭"],
    ["知徹澄孃", "舌上"],
    ["來", "半舌"],
    ["精清從心邪", "齒頭"],
    ["莊初崇生俟", "正齒二"],
    ["章昌船書常", "正齒三"],
    ["日", "半齒"],
    ["見溪羣疑", "牙"],
    ["影云以", "喉影"],
    ["曉匣", "喉曉"],
  ].find(([各母]) => 各母.includes(母))?.[1] ?? "?";

  switch (韻) {
    // 通攝
    case "東":
      if (舒入 === "舒") {
        if (呼 === "合" && 等 === "三") {
          if (聲組 === "唇") return "ɔŋ";
          return "iɔŋ";
        }
        return "ɔŋ";
      }
      if (呼 === "合") {
        if (等 === "三") {
          if (["唇", "齒頭", "正齒二"].includes(聲組)) return "ɔk";
          return "iɔk";
        }
        return "ɔk";
      }
      return "iɔk";
    case "冬":
      if (舒入 === "舒") return "ɔŋ";
      if (呼 === "合") return "ɔk";
      return "iɔk";
    case "鍾":
      if (舒入 === "舒") {
        if (呼 === "合") {
          if (等 === "三" && ["唇", "半舌"].includes(聲組)) return "ɔŋ";
          return "iɔŋ";
        }
        return "ɔŋ";
      }
      return "iɔk";

    // 江攝
    case "江":
      if (舒入 === "舒") {
        if (呼 === "開" && 等 === "二" && 聲組 === "舌上") return "ɔŋ";
        return "aŋ";
      }
      if (呼 === "開" && 等 === "二" && ["舌上", "正齒二", "喉影"].includes(聲組)) return "ɔk";
      return "ak";

    // 止攝
    case "支":
      if (舒入 === "舒" && 呼 === "開" && 等 === "三" && 聲組 === "齒頭") return "ɯ";
      if (舒入 === "舒" && 呼 === "開" && 等 === "三" && 聲組 === "正齒二") return "a";
      if (舒入 === "舒" && 呼 === "合") return "ui";
      return "i";
    case "脂":
      if (舒入 === "舒" && 呼 === "開" && 等 === "三" && 聲組 === "舌頭") return "e";
      if (舒入 === "舒" && 呼 === "開" && 等 === "三" && 聲組 === "齒頭") return "ɯ";
      if (舒入 === "舒" && 呼 === "開" && 等 === "三" && 聲組 === "正齒二") return "ai";
      if (舒入 === "舒" && 呼 === "合") {
        if (等 === "三" && 聲組 === "正齒二") return "ue";
        return "ui";
      }
      return "i";
    case "之":
      if (舒入 === "舒" && 呼 === "開" && 等 === "三" && ["齒頭", "正齒二"].includes(聲組)) return "ɯ";
      if (舒入 === "舒" && 呼 === "合") {
        if (等 === "三" && 聲組 === "正齒二") return "ue";
        return "ui";
      }
      return "i";
    case "微":
      if (舒入 === "舒") {
        if (呼 === "開") return "i";
        return "ui";
      }
      return "i";

    // 遇攝
    case "魚":
      if (舒入 === "舒") {
        if (等 === "三") {
          if (聲組 === "正齒二") return "ɔ";
          if (呼 === "開") return "ɯ";
          if (呼 === "合") return "u";
          return "ɔ";
        }
        if (呼 === "開") return "ɯ";
        return "ɔ";
      }
      return "ɔ";
    case "虞":
      if (舒入 === "舒" && 呼 === "開") {
        if (等 === "三" && 聲組 === "正齒二") return "ɔ";
        return "ɯ";
      }
      if (舒入 === "舒" && 呼 === "合") {
        if (等 === "三" && 聲組 === "正齒二") return "ɔ";
        return "u";
      }
      return "ɔ";
    case "模":
      if (舒入 === "舒" && 呼 === "開") {
        if (等 === "三" && 聲組 === "正齒二") return "ɔ";
        return "ɯ";
      }
      return "ɔ";

    // 蟹攝
    case "齊":
      if (舒入 === "舒") {
        if (呼 === "合") return "ui";
        return "e";
      }
      return "ai";
    case "佳":
      if (舒入 === "舒" && 呼 === "開" && 等 === "二" && 聲組 === "喉影") return "ua";
      if (舒入 === "舒" && 呼 === "合") return "ua";
      return "ai";
    case "皆":
      if (舒入 === "舒" && 呼 === "合") return "uai";
      return "ai";
    case "夬":
      if (舒入 === "舒") {
        if (呼 === "開") {
          if (等 === "一") return "ai";
          if (等 === "二") {
            if (聲組 === "喉影") return "ua";
            return "ai";
          }
          return "e";
        }
        if (呼 === "合") {
          if (等 === "二" && 聲組 === "牙") return "ue";
          return "ua";
        }
        if (等 === "一") return "ue";
        if (等 === "二") return "ai";
        return "e";
      }
      return "ai";
    case "灰":
      if (舒入 === "舒") {
        if (呼 === "開") {
          if (等 === "一") return "ai";
          if (等 === "二") {
            if (聲組 === "喉影") return "ua";
            return "ai";
          }
          return "e";
        }
        if (呼 === "合") {
          if (等 === "一" && ["舌頭", "半舌", "齒頭"].includes(聲組)) return "ui";
          return "ue";
        }
        if (等 === "一") return "ue";
        if (等 === "二") return "ai";
        return "e";
      }
      return "ai";
    case "咍":
      if (舒入 === "舒") {
        if (呼 === "開") return "ai";
        if (呼 === "合") {
          if (等 === "一") {
            if (["舌頭", "半舌", "齒頭"].includes(聲組)) return "ui";
            return "ue";
          }
          if (等 === "二") {
            if (聲組 === "喉曉") return "ua";
            return "uai";
          }
          if (等 === "三") {
            if (聲組 === "齒頭") return "ui";
            return "ue";
          }
          return "ui";
        }
        if (等 === "一") return "ue";
        if (等 === "二") return "ai";
        return "e";
      }
      return "ai";
    case "祭":
      if (舒入 === "舒") {
        if (呼 === "合") {
          if (等 === "三" && 聲組 === "齒頭") return "ui";
          return "ue";
        }
        return "e";
      }
      return "ai";
    case "泰":
      if (舒入 === "舒") {
        if (呼 === "開") return "ai";
        return "ue";
      }
      return "ai";
    case "廢":
      if (舒入 === "舒") {
        if (呼 === "開") {
          if (等 === "一") return "ai";
          if (等 === "二") {
            if (聲組 === "喉影") return "ua";
            return "ai";
          }
          return "e";
        }
        if (呼 === "合") return "ue";
        return "ui";
      }
      return "ai";

    // 臻攝
    case "真":
      if (舒入 === "舒") {
        if (呼 === "合") return "un";
        return "in";
      }
      if (呼 === "開" && 等 === "三" && 聲組 === "牙") return "iat";
      if (呼 === "合") return "ut";
      return "it";
    case "諄":
    case "文":
    case "殷":
    case "魂":
      if (舒入 === "舒") {
        if (呼 === "開" && 等 === "一") return "un";
        if (呼 === "開" && 等 === "三" && 聲組 === "牙") return "un";
        if (呼 === "合") return "un";
        return "in";
      }
      if (呼 === "開" && 等 === "三" && 聲組 === "牙") return "iat";
      if (呼 === "合") return "ut";
      return "it";
    case "臻":
      if (舒入 === "舒") {
        if (呼 === "合") return "un";
        return "in";
      }
      if (呼 === "合") return "ut";
      return "it";
    case "欣":
      if (舒入 === "舒") {
        if (呼 === "") return "in";
        return "un";
      }
      if (呼 === "合") return "ut";
      return "it";
    case "痕":
      if (舒入 === "舒") {
        if (呼 === "") return "in";
        return "un";
      }
      if (呼 === "開" && 等 === "三" && 聲組 === "牙") return "iat";
      if (呼 === "合") return "ut";
      return "it";

    // 山攝
    case "元":
      if (舒入 === "舒") {
        if (呼 === "開") return "ian";
        return "uan";
      }
      if (呼 === "開") return "iat";
      return "uat";
    case "寒":
      if (舒入 === "舒") {
        if (呼 === "開") {
          if (等 === "一" && 聲組 === "唇") return "uan";
          return "an";
        }
        if (呼 === "合") return "uan";
        if (等 === "二") return "an";
        return "ian";
      }
      if (呼 === "開") {
        if (等 === "一" && 聲組 === "唇") return "uat";
        return "at";
      }
      if (呼 === "合") return "uat";
      if (等 === "二") return "at";
      if (等 === "四") return "iat";
      return "uat";
    case "桓":
      if (舒入 === "舒") {
        if (呼 === "開") {
          if (等 === "一") {
            if (聲組 === "唇") return "uan";
            return "an";
          }
          if (等 === "二") return "an";
          return "ian";
        }
        if (呼 === "合") {
          if (等 === "四") {
            if (聲組 === "牙") return "uan";
            return "ian";
          }
          return "uan";
        }
        if (等 === "二") return "an";
        return "ian";
      }
      if (呼 === "開") {
        if (等 === "一") {
          if (聲組 === "唇") return "uat";
          return "at";
        }
        if (等 === "二") return "at";
        return "iat";
      }
      if (呼 === "合") {
        if (等 === "四" && 聲組 === "喉曉") return "iat";
        return "uat";
      }
      if (等 === "二") return "at";
      if (等 === "四") return "iat";
      return "uat";
    case "刪":
      if (舒入 === "舒") {
        if (呼 === "合") return "uan";
        return "an";
      }
      if (呼 === "開") return "at";
      if (呼 === "合") return "uat";
      return "ã";
    case "山":
      if (舒入 === "舒") {
        if (呼 === "合") return "uan";
        return "an";
      }
      if (呼 === "合") return "uat";
      return "at";
    case "先":
      if (舒入 === "舒") {
        if (呼 === "合" && 等 === "四" && 聲組 === "牙") return "uan";
        return "ian";
      }
      if (呼 === "合") {
        if (等 === "四" && 聲組 === "喉曉") return "iat";
        return "uat";
      }
      return "iat";
    case "仙":
      if (舒入 === "舒") {
        if (呼 === "合") return "uan";
        return "ian";
      }
      if (呼 === "合") return "uat";
      return "iat";

    // 效攝
    case "蕭": case "宵": return "iau";
    case "肴":
      if (舒入 === "舒" && 呼 === "開") return "au";
      return "iau";
    case "豪":
      if (舒入 === "舒" && 呼 === "開") {
        if (等 === "一" && ["唇", "喉影"].includes(聲組)) return "o";
        return "ɔ";
      }
      return "iau";

    // 果攝
    case "歌":
      if (舒入 === "舒" && 呼 === "開" && 等 === "一" && ["唇", "半舌", "喉影", "喉曉"].includes(聲組)) return "o";
      if (舒入 === "舒" && 呼 === "合" && 等 === "三") return "io";
      return "ɔ";
    case "戈":
      if (舒入 === "舒" && 等 === "一" && 呼 === "開" && ["唇", "半舌", "喉影", "喉曉"].includes(聲組)) return "o";
      if (舒入 === "舒" && 等 === "三") {
        if (呼 === "") return "ɔ";
        return "io";
      }
      return "ɔ";

    // 假攝
    case "麻":
      if (舒入 === "舒" && 呼 === "開" && 等 === "三") return "ia";
      if (舒入 === "舒" && 呼 === "合") return "ua";
      return "a";

    // 宕攝
    case "陽":
      if (舒入 === "舒") {
        if (呼 === "開") {
          if (等 === "三" && 聲組 === "正齒二") return "ɔŋ";
          return "iɔŋ";
        }
        return "ɔŋ";
      }
      if (呼 === "開") {
        if (等 === "三" && 聲組 === "舌上") return "oʔ";
        return "iɔk";
      }
      return "ɔk";
    case "唐":
      if (舒入 === "舒") return "ɔŋ";
      return "ɔk";

    // 梗攝
    case "庚":
      if (舒入 === "舒") {
        if (呼 === "開" && 等 === "二" && 聲組 === "正齒二") return "iaŋ";
        if (呼 === "開" && 等 === "二" && 聲組 === "牙") return "ŋ";
        if (呼 === "開" && 等 === "三" && 聲組 === "正齒二") return "ŋ";
        if (呼 === "合" && 等 === "二") {
          if (聲組 === "喉曉") return "iŋ";
          return "ɔŋ";
        }
        return "iŋ";
      }
      return "iak";
    case "耕":
      if (舒入 === "舒") {
        if (呼 === "開" && 等 === "二" && 聲組 === "正齒二") return "ŋ";
        if (呼 === "合") return "ɔŋ";
        return "iŋ";
      }
      if (呼 === "開" && 等 === "二" && 聲組 === "喉曉") return "at";
      return "iak";
    case "清":
    case "青":
      if (舒入 === "舒") return "iŋ";
      return "iak";

    // 曾攝
    case "蒸":
      if (舒入 === "舒") {
        if (呼 === "合") return "ɔŋ";
        return "iŋ";
      }
      if (呼 === "開" && 等 === "三" && 聲組 === "齒頭") return "it";
      return "iak";
    case "登":
      if (舒入 === "舒") {
        if (呼 === "開" && 等 === "一" && 聲組 === "舌頭") return "iŋ";
        if (呼 === "合") return "ɔŋ";
        return "ŋ";
      }
      if (呼 === "") return "ɔk";
      return "iak";

    // 流攝
    case "尤":
      if (舒入 === "舒" && 呼 === "開" && 等 === "三" && 聲組 === "唇") return "u";
      if (舒入 === "舒" && 呼 === "開" && 等 === "三" && 聲組 === "正齒二") return "o";
      return "iu";
    case "侯":
      if (舒入 === "舒" && 呼 === "開") {
        if (等 === "一" && 聲組 === "齒頭") return "o";
        if (等 === "一" && 聲組 === "喉影") return "au";
        return "io";
      }
      return "iu";
    case "幽": return "iu";

    // 深攝
    case "侵":
      if (舒入 === "舒") {
        if (呼 === "開" && 等 === "三" && 聲組 === "正齒二") return "əm";
        return "im";
      }
      return "ip";

    // 咸攝
    case "覃":
    case "銜":
      if (舒入 === "舒") {
        if (呼 === "合") return "uan";
        return "am";
      }
      if (呼 === "開") return "ap";
      if (呼 === "合") return "uat";
      return "iap";
    case "談":
      if (舒入 === "舒") {
        if (呼 === "合") return "uan";
        return "am";
      }
      if (呼 === "開") {
        if (等 === "一" && 聲組 === "牙") return "aʔ";
        return "ap";
      }
      if (呼 === "合") return "uat";
      return "iap";
    case "鹽":
    case "添":
      if (舒入 === "舒") {
        if (呼 === "開") return "iam";
        if (呼 === "合") return "uan";
        return "am";
      }
      if (呼 === "合") return "uat";
      return "iap";
    case "咸":
      if (舒入 === "舒") {
        if (呼 === "開" && 等 === "二" && 聲組 === "牙") return "iam";
        if (呼 === "合") return "uan";
        return "am";
      }
      if (呼 === "開") return "ap";
      if (呼 === "合") return "uat";
      return "iap";
    case "嚴":
      if (舒入 === "舒") {
        if (呼 === "開") {
          if (等 === "三" && 聲組 === "喉影") return "a";
          return "iam";
        }
        if (呼 === "合") return "uan";
        return "am";
      }
      if (呼 === "合") return "uat";
      return "iap";
    case "凡":
      if (舒入 === "舒") {
        if (呼 === "開") {
          if (["一", "二"].includes(等)) return "am";
          return "iam";
        }
        if (呼 === "合") return "uan";
        return "am";
      }
      if (呼 === "開" && ["一", "二"].includes(等)) return "ap";
      if (呼 === "合") return "uat";
      return "iap";

    default: return "uan";
  }
}

function 聲調規則() {
  const 清聲母 = 清濁 === "全清" || 清濁 === "次清";
  if (!清濁) return "";
  switch (聲) {
    case "平": return 清聲母 ? "¹" : "²";
    case "上": return 清濁 === "全濁" ? "⁴" : "³"; // 次濁歸陰上
    case "去": return 清聲母 ? "⁵" : "⁶";
    case "入": return 清聲母 ? "⁷" : "⁸";
    default: return "";
  }
}

return 聲母規則() + 韻母規則() + 聲調規則();
