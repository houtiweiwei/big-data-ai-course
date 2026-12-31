# -*- coding: utf-8 -*-
"""把本人 2026-12-30 晚通过《20 条盲测_分阶段作答页》真实完成的作答，合并成「已填写」打分表。

输入（均为原始留档，不改动）：
  results/blind_sample20.json      匿名样本 20 条（标题/正文节选/来源/发布日期，揭晓后含标准答案与模型建议）
  盲测作答_真实恢复.json            作答页本地存储恢复的原始作答（两次判定、起止时间戳、耗时、自评说明）
  盲测逐条结果分析.json             据标准答案机算的逐条命中/改判/类型
输出：
  盲测打分表_已填写_2026-12-30.csv  前 12 列 = 打分表原栏（本人填写）；后 3 列 = 揭晓后客观复盘
"""
import csv, json, os

BASE = os.path.dirname(os.path.abspath(__file__))
J = lambda name: json.load(open(os.path.join(BASE, name), encoding="utf-8"))

S = J(os.path.join("results", "blind_sample20.json"))
ANS = J("盲测作答_真实恢复.json")["rows"]
ANA = J("盲测逐条结果分析.json")["items"]
assert len(S) == len(ANS) == len(ANA) == 20
assert [x["编号"] for x in S] == [x["id"] for x in ANS] == [x["id"] for x in ANA]

# 客观复盘一句话（据标准答案）
def review(it):
    t = it["类型"]
    if t == "改对·模型补位":
        return "初判错；模型判对，看建议后改对（+1）"
    if t == "改错·盲信":
        return "初判对；模型判错，跟着模型改错（盲信偏差，−1）"
    if t == "改判仍错":
        return "初判错；模型也错，跟着模型改后仍错"
    if t == "坚持对的·人工纠偏":
        return "初判对；模型判错，顶住没改（人工纠偏）"
    if t == "坚持对的":
        return "初判对，重判仍对（人工与模型一致）"
    if t == "维持错判":
        return "初判错；重判仍错（模型判对但未采纳）" if it["模型命中"] else "初判错；重判仍错（模型也错）"
    raise ValueError(t)

# 本人自评与标准答案核对是否一致
def mismatch(case, it):
    if not case:
        return False
    if case.startswith("模型正确"):
        return not it["模型命中"]
    if case.startswith("人工纠偏"):
        return it["类型"] != "坚持对的·人工纠偏"
    if case.startswith("盲信偏差"):
        return it["类型"] != "改错·盲信"
    return False

FIELDS = ["编号", "标题", "正文节选", "来源", "发布日期",
          "纯人工判定主题", "纯人工耗时_秒", "纯人工开始时间戳", "纯人工结束时间戳",
          "看模型建议后重判主题", "重判耗时_秒", "是否盲信或纠偏_说明",
          "标准答案_揭晓后", "模型建议_揭晓后", "客观复盘_据标准答案"]

rows = []
for s, a, it in zip(S, ANS, ANA):
    case, why = (a.get("case") or "").strip(), (a.get("why") or "").strip()
    note = (case + "：" + why) if (case and why) else case
    rv = review(it)
    if mismatch(case, it):
        rv += "｜⚠ 本人自评「%s」与标准答案核对不符，以本列客观复盘为准" % case
    rows.append({
        "编号": s["编号"], "标题": s["标题"], "正文节选": s["正文节选"], "来源": s["来源"], "发布日期": s["发布日期"],
        "纯人工判定主题": a["m1"], "纯人工耗时_秒": a["t1"],
        "纯人工开始时间戳": a["s1"], "纯人工结束时间戳": a["e1"],
        "看模型建议后重判主题": a["m2"], "重判耗时_秒": a["t2"],
        "是否盲信或纠偏_说明": note,
        "标准答案_揭晓后": it["标准答案"], "模型建议_揭晓后": it["模型建议"], "客观复盘_据标准答案": rv,
    })

out = os.path.join(BASE, "盲测打分表_已填写_2026-12-30.csv")
with open(out, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows)

t1, t2 = sum(int(r["纯人工耗时_秒"]) for r in rows), sum(int(r["重判耗时_秒"]) for r in rows)
h1 = sum(r["纯人工判定主题"] == r["标准答案_揭晓后"] for r in rows)
h2 = sum(r["看模型建议后重判主题"] == r["标准答案_揭晓后"] for r in rows)
print("已生成：", out)
print("纯人工命中 %d/20（%d%%），总耗时 %d 秒；重判命中 %d/20（%d%%），总耗时 %d 秒" % (h1, h1 * 5, t1, h2, h2 * 5, t2))
for r in rows:
    if "⚠" in r["客观复盘_据标准答案"]:
        print("  自评≠客观：", r["编号"], r["是否盲信或纠偏_说明"][:24])
