# -*- coding: utf-8 -*-
"""
长期运行入口 · 时政↔考题↔申论 检测器（模型一次训练，长期复用）
================================================================
模型文件：results/topic_model.json（已训练好，断网可加载）

用法：
  双击「检测器.bat」或 python predict.py
      → 持续检测模式：输入时政标题，实时判断进没进国考/省考/申论、怎么掌握、怎么写进申论；q 退出
  python predict.py --title "..." --content "..."     单条检测
  python predict.py --csv 新时政.csv --out 检测结果.csv  批量检测（需含 title、content 列）
  python predict.py --check                            模型与真值库自检
"""
import argparse
import csv
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

import detector as D
import topic_taxonomy as TT
import topic_classifier as TC

BASE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE, "results", "topic_model.json")
TEST_PATH = os.path.join(BASE, "data", "topic_test.csv")


def load_model():
    if not os.path.exists(MODEL_PATH):
        print("未找到模型，正在自动训练并保存……")
        TC.run()
    with open(MODEL_PATH, encoding="utf-8") as f:
        return json.load(f)


def interactive(model):
    print("=" * 72)
    print("  时政 ↔ 考题 ↔ 申论 检测器 · 长期运行（随时可用）")
    print("=" * 72)
    print(f"  模型：results/topic_model.json｜训练于 {model.get('trained_at','未知')}"
          f"｜{model.get('vocab_size')} 特征｜10 个考公高频主题")
    print("  输入时政标题即可检测；输入 q 退出。")
    while True:
        try:
            title = input("\n请输入时政标题（q 退出）：").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。"); break
        if title.lower() in ("q", "quit", "exit", "退出"):
            print("已退出。"); break
        if not title:
            print("标题不能为空。"); continue
        try:
            content = input("请输入正文/要点（可留空直接回车）：").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。"); break
        print(D.format_report(D.analyze(title, content, model)))


def single(model, title, content):
    print(D.format_report(D.analyze(title, content, model)))


def batch(model, in_path, out_path):
    with open(in_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader); fields = list(reader.fieldnames or [])
    if not rows:
        print("输入 CSV 为空。"); return 1
    for col in ("title", "content"):
        if col not in fields:
            print(f"输入 CSV 缺少必需列：{col}"); return 1
    add = ["topic", "in_exam", "in_shenlun", "relation_level", "shenlun_hits", "mastery", "shenlun_use", "ability"]
    for c in add:
        if c not in fields:
            fields.append(c)
    for r in rows:
        res = D.analyze(r.get("title", ""), r.get("content", ""), model)
        r["topic"] = res["topic"]
        r["in_exam"] = "是" if res["in_exam"] else "否"
        r["in_shenlun"] = "是" if res["in_shenlun"] else "否"
        r["relation_level"] = res["relation_level"]
        r["shenlun_hits"] = "；".join(f"{h['year']}{h['exam']}《{h['theme']}》" for h in res["shenlun_hits"][:3])
        r["mastery"] = res["mastery"]
        r["shenlun_use"] = res["shenlun_use"]
        r["ability"] = res["ability"]
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)
    print(f"批量检测完成：{len(rows)} 条 → {out_path}")
    print(f"  命中国考/省考：{sum(r['in_exam']=='是' for r in rows)} 条"
          f"｜命中申论：{sum(r['in_shenlun']=='是' for r in rows)} 条")
    return 0


def check(model):
    ok = True
    def item(name, cond, detail=""):
        nonlocal ok
        if not cond: ok = False
        print(f"  [{'通过' if cond else '失败'}] {name}" + (f" —— {detail}" if detail else ""))
    print("=" * 72)
    print("  模型与真值库自检")
    print("=" * 72)
    item("模型文件存在且可读", os.path.exists(MODEL_PATH) and os.path.getsize(MODEL_PATH) > 1000,
         f"{os.path.getsize(MODEL_PATH)//1024} KB" if os.path.exists(MODEL_PATH) else "缺失")
    item("主题体系 10+1 类齐全", len(TT.TOPICS) == 11 and model.get("categories") == [t["name"] for t in TT.TOPICS])
    item("词表非空", model.get("vocab_size", 0) > 100, f"{model.get('vocab_size')} 特征")
    exam = TT.load_exam()
    item("真题真值库含历年申论主题", len(exam["shenlun_themes"]) >= 25, f"{len(exam['shenlun_themes'])} 条")
    item("真题真值库附公开来源", len(exam["sources"]) >= 8, f"{len(exam['sources'])} 个来源")
    item("常识时政考点齐全", len(exam["changshi_points"]) >= 5, f"{len(exam['changshi_points'])} 类")
    with open(TEST_PATH, encoding="utf-8-sig", newline="") as f:
        sample = next(csv.DictReader(f))
    r1 = D.analyze(sample["title"], sample["content"][:600], model)
    r2 = D.analyze(sample["title"], sample["content"][:600], model)
    item("加载模型即可实时检测", r1["topic"] in TT.VALUE_NAMES if hasattr(TT, "VALUE_NAMES")
         else r1["topic"] in [t["name"] for t in TT.TOPICS], f"示例：{r1['topic']}")
    item("同输入结果稳定可复现", r1 == r2)
    item("输出含关系/掌握/申论用法", all(r1.get(k) for k in ("relation", "mastery", "shenlun_use", "ability")))
    print("=" * 72)
    print("  ★ 自检通过，检测器可长期运行！" if ok else "  ! 自检未通过，请运行一键运行.bat")
    print("=" * 72)
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="时政↔考题↔申论 检测器 · 长期运行入口")
    ap.add_argument("--title"); ap.add_argument("--content", default="")
    ap.add_argument("--csv"); ap.add_argument("--out")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    model = load_model()
    if args.check:
        return check(model)
    if args.title:
        single(model, args.title, args.content); return 0
    if args.csv:
        out = args.out or os.path.splitext(args.csv)[0] + "_检测结果.csv"
        return batch(model, args.csv, out)
    interactive(model)
    return 0


if __name__ == "__main__":
    sys.exit(main())
