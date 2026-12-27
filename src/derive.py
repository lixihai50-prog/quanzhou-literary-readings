# -*- coding: utf-8 -*-
"""
derive.py — 中古汉语 -> 泉州方言文读音 推导引擎 (v2)

加载 rules_model_v2.json（由 stage2i_final.py 生成），根据一个字的《广韵》音韵地位
（声母 / 等第 / 韵目 / 声调 / 开合 / 清浊）推导其"应该的"泉州文读音。

v2 相对 v1 的改进：
  * 声母规则增加「輕唇」与「平仄」条件；当前细级表对幫、滂、並的
    三等轻唇韵目给 h，明母仍按默认声母推导
  * 韵母规则由 (攝,等,開合,舒入,五音) 升级为
      (韻目,等,呼,舒入,聲組) → … → (攝)  八级层级回退
  * 呼（開合）用与 tshet-uinh 一致的 canon_kh() 规范，保证与官方推导器方案完全一致

用法:
    python derive.py 見 三 陽 宕 平 開 全清
    python derive.py 幫 三 陽 宕 平 合 全清
"""
import argparse
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qz_model as Q

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(os.path.dirname(HERE), "model", "rules_model_v2.json")


class Deriver:
    def __init__(self, model_path=MODEL_PATH):
        with open(model_path, encoding="utf-8") as fh:
            m = json.load(fh)
        self.tone_rule = m["tone_rule"]
        self.m = Q.deser(m)
        self.meta = m["meta"]

    def explain(self, feat):
        for i, kf in enumerate(self.m.yun.levels):
            c = self.m.yun.tabs[i].get(kf(feat))
            if c and sum(c.values()) >= self.m.yun.thresholds[i]:
                return "yun L%d %s" % (i + 1, kf(feat))
        return "yun global"

    def derive(self, zg_init, zg_deng, zg_yun, zg_tone, zg_kaihe, zg_qingzhuo, cn=""):
        f = Q.features(zg_init, zg_deng, zg_yun, zg_tone, zg_kaihe, cn)
        initial = self.m.init.predict(f)
        yunmu = self.m.yun.predict(f)
        tone = self.tone_rule.get(zg_tone + "|" + zg_qingzhuo, "")
        return {"initial": initial, "yunmu": yunmu, "tone": tone,
                "呼": f["kh"], "聲組": f["sz"], "輕唇": f["lip"] == "1",
                "rule": self.explain(f)}


def _derive_line(d, p):
    # p = [声母, 等, 韵目, 摄, 声调, 开合, 清浊]  (摄 仅用于显示)
    init, deng, yun, she, tone, kaihe, qz = p[:7]
    r = d.derive(init, deng, yun, tone, kaihe, qz)
    return ("%s %s %s %s %s %s %s -> 声母=%s 韵母=%s 声调=%s  [%s, 呼=%s, 聲組=%s%s]"
            % (init, deng, yun, she, tone, kaihe, qz, r["initial"], r["yunmu"], r["tone"],
               r["rule"], r["呼"] or "-", r["聲組"], ", 輕唇" if r["輕唇"] else ""))


def main():
    parser = argparse.ArgumentParser(description="按中古音韵地位推导泉州文读")
    parser.add_argument("--model", default=MODEL_PATH, help="使用指定的规则表 JSON")
    parser.add_argument("position", nargs="*", help="声母 等 韵目 摄 声调 开合 清浊")
    args = parser.parse_args()
    d = Deriver(args.model)
    if args.position:
        if len(args.position) < 7:
            print("用法: python derive.py 声母 等 韵目 摄 声调 开合 清浊")
            print("示例: python derive.py 見 三 陽 宕 平 開 全清")
            return
        print(_derive_line(d, args.position))
    else:
        print("# 中古音韵地位(声母 等 韵目 摄 声调 开合 清浊) -> 泉州文读  (Ctrl-C 退出)")
        for line in sys.stdin:
            p = line.strip().split()
            if len(p) < 7:
                continue
            print(_derive_line(d, p))


if __name__ == "__main__":
    main()
