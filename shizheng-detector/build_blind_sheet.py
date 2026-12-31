# -*- coding: utf-8 -*-
"""生成 20 条盲测空白模板（匿名样本，需要时重跑）与答案揭晓表（分开，防提前泄题）。
本人已填写的版本见 盲测打分表_已填写_2026-12-30.csv（由 build_blind_filled.py 从真实作答生成）。"""
import csv, json, os
BASE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(BASE, "results", "blind_sample20.json"), encoding="utf-8"))

# 1) 匿名打分表（先只做纯人工，看不到标准答案与模型建议）
sheet = os.path.join(BASE, "盲测打分表_空白模板.csv")
fields = ["编号", "标题", "正文节选", "来源", "发布日期",
          "纯人工判定主题", "纯人工耗时_秒", "纯人工开始时间戳", "纯人工结束时间戳",
          "看模型建议后重判主题", "重判耗时_秒", "是否盲信或纠偏_说明"]
with open(sheet, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for item in S:
        w.writerow({k: item.get(k, "") for k in ["编号", "标题", "正文节选", "来源", "发布日期"]})

# 2) 答案揭晓表（做完纯人工后再打开核对）
ans = os.path.join(BASE, "盲测答案揭晓表_做完再看.csv")
with open(ans, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["编号", "标准答案主题", "模型建议主题", "人工是否命中", "模型是否命中", "原文链接"])
    w.writeheader()
    for item in S:
        w.writerow({"编号": item["编号"], "标准答案主题": item["标准答案(评测后揭晓)"],
                    "模型建议主题": item["模型建议(评测后揭晓)"], "原文链接": item["原文链接"]})

print("已生成：", sheet, "（20 条匿名样本）")
print("已生成：", ans, "（做完纯人工后再打开）")
