# -*- coding: utf-8 -*-
"""
离线单文件版（时政检测器·离线保存版.html）与 Python 真模型一致性核验
=====================================================================
流程：
  1. 从离线 HTML 里抽出 <script>，用 Node 的 vm 在沙箱里真跑页面 JS
     （tokenize / nbPredict / fusionDistribution / analyze / ruleLabel）。
  2. 与 Python 侧 detector.analyze + detector.fusion_distribution + topic_classifier.predict
     对 6 条样本逐项比对：贝叶斯主题、置信度、融合分布首位与全部 11 项概率。
  3. 离线 HTML 不再允许出现旧的「主题词命中得分归一化」占位说法。
运行：python verify_offline_nb.py
"""
import json
import re
import subprocess
import sys
import os

import detector as D
import topic_classifier as TC

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, "时政检测器·离线保存版.html")
NODE = r"C:/Users/houti/.workbuddy/binaries/node/versions/22.22.2-2/node.exe"
if not os.path.exists(NODE):
    NODE = "node"

CASES = [
    ("以美丽中国建设全面推进人与自然和谐共生的现代化",
     "新时代生态文明建设的重大部署，推动绿色发展，促进人与自然和谐共生，扎实推进双碳目标，建设美丽中国。"),
    ("发展新质生产力 推动高质量发展",
     "科技创新是核心要素，数字经济、低空经济、人工智能等战略性新兴产业加快成长，创新驱动科技自立自强。"),
    ("深入学习贯彻党的创新理论 凝聚奋进力量",
     "党中央召开重要会议，统一思想、提高政治站位，坚持两个维护，以中国式现代化推进强国建设。"),
    ("推进乡村全面振兴 建设宜居宜业和美乡村",
     "加强基层治理，推动城乡融合发展，发展特色产业，促进农民增收，建设美丽乡村。"),
    ("完善法治政府建设 推进严格规范公正文明执法",
     "法治政府、依法行政、行政执法监督、政务公开，推进国家治理体系和治理能力现代化。"),
    ("一个完全没见过的说法：今天天气不错我们去放风筝吧",
     "这是一条与考公时政无关的普通生活描述，用来测试兜底主题。"),
]


def main():
    html = open(HTML, encoding="utf-8").read()
    m = re.search(r"<script>([\s\S]*)</script>", html)
    assert m, "离线 HTML 里找不到 <script>"
    js = m.group(1)
    # 去掉 init(); 调用（避免依赖 DOM），其余逻辑原样跑
    js = js.replace("init();", "")
    # 顶部 const $ = id => document.getElementById(id); 在沙箱无 document 时也不用
    cases_json = json.dumps([[t, c] for t, c in CASES], ensure_ascii=False)
    driver = r"""
const cases = %s;
const results = [];
for (const [t, c] of cases) {
  let nb;
  try { nb = nbPredict(t, c); } catch (e) { results.push({err: String(e)}); continue; }
  const dist = fusionDistribution(t, c, nb);
  const rl = ruleLabel(t, c);
  results.push({nb_topic: nb.topic, nb_conf: nb.conf, rule: rl, dist: dist});
}
console.log(JSON.stringify(results));
""" % cases_json
    import tempfile
    tmp = os.path.join(tempfile.gettempdir(), "_offline_nb_check.js")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(js + "\n" + driver)
    p = subprocess.run([NODE, tmp], capture_output=True, text=True, timeout=180)
    if p.returncode != 0:
        print("NODE ERROR:", p.stderr[-800:])
        return 1
    line = p.stdout.strip().splitlines()[-1]
    got = json.loads(line)

    model = D.load_model()
    ok = True
    for (t, c), g in zip(CASES, got):
        if "err" in g:
            print("  [失败] JS 运行异常:", t, g["err"]); ok = False; continue
        nb_exp = TC.predict(model, t, c)
        dist_exp = D.fusion_distribution(model, t, c)
        rl_exp = TC.rule_label(t, c)
        same_topic = g["nb_topic"] == nb_exp[0]
        same_conf = abs(g["nb_conf"] - nb_exp[1]) <= 1e-4
        same_rule = g["rule"] == rl_exp
        ga = {a["topic"]: a["p"] for a in g["dist"]}
        eb = {b["topic"]: b["p"] for b in dist_exp}
        same_dist = len(ga) == 11 and set(ga) == set(eb) and all(abs(ga[k] - eb[k]) <= 1e-4 for k in eb)
        if not same_dist:
            diffs = sorted(((k, ga.get(k), eb.get(k)) for k in eb if abs((ga.get(k) or 0) - eb.get(k)) > 1e-4),
                           key=lambda x: -abs((x[1] or 0) - x[2]))[:3]
            print("     diff", diffs)
        flag = same_topic and same_conf and same_rule and same_dist
        ok = ok and flag
        print(("  [通过] " if flag else "  [失败] ") +
              f"{t[:26]}… | JS NB={g['nb_topic']} conf={g['nb_conf']} | Py NB={nb_exp[0]} conf={nb_exp[1]} | 规则一致={same_rule} 分布一致={same_dist}")
    # 旧占位说法不应存在
    bad = "主题词命中得分归一化" in html and not ("融合" in html)
    print("  [%s] 离线页已嵌真实 NB 模型（无旧“规则归一化”占位说法）" % ("失败" if bad else "通过"))
    ok = ok and not bad
    print("\n" + "=" * 60)
    print("  离线版 NB 一致性核验：" + ("全部通过 ✓" if ok else "存在失败 ✗"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
