# -*- coding: utf-8 -*-
"""
现场演示：时政 ↔ 考题 ↔ 申论 检测器（学生考公视角）
====================================================
运行：python demo.py（或双击「现场演示.bat」）
零第三方依赖，断网可跑。
"""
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

BASE = os.path.dirname(os.path.abspath(__file__))
EFF = os.path.join(BASE, "data", "effective_shizheng.csv")
RESULTS = os.path.join(BASE, "results")
EXAM = TT.load_exam()


def load_rows():
    with open(EFF, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def show_topics():
    print("\n" + "=" * 72)
    print("10 类考公高频主题 ↔ 真题 ↔ 怎么掌握（检测器判定依据）")
    print("=" * 72)
    for i, t in enumerate(TT.TOPICS, 1):
        s, c = TT.match_exam(t["name"])
        print(f"\n[{i}] {t['name']}　（对照：申论 {len(s)} 条 / 常识 {len(c)} 条）")
        print(f"    关键词：{'、'.join(t['keywords'][:8]) or '兜底类'}")
        print(f"    关系：{t['relation']}")
        print(f"    掌握：{t['mastery']}")
        print(f"    申论用法：{t['shenlun_use']}")
        print(f"    培养能力：{t['ability']}")


def show_exam_table():
    print("\n" + "=" * 72)
    print("历年国考/省考申论主题真值表（公开可核验）")
    print("=" * 72)
    for th in EXAM["shenlun_themes"]:
        print(f"  {th['year']} {th['exam']}·{th['paper']}：《{th['theme']}》"
              f"｜{th['field']}｜来源 {th['source']}")
    print("\n真题来源清单：")
    for s in EXAM["sources"]:
        print(f"  {s['id']} {s['name']}：{s['url']}")


def show_stats():
    p = os.path.join(RESULTS, "detect_results.json")
    if not os.path.exists(p):
        print("请先运行 detect_report.py。")
        return
    d = json.load(open(p, encoding="utf-8"))
    rs = d["results"]
    n = len(rs)
    in_exam = sum(r["in_exam"] for r in rs)
    in_sl = sum(r["in_shenlun"] for r in rs)
    print("\n" + "=" * 72)
    print("全量检测统计（993 条真实时政）")
    print("=" * 72)
    print(f"  真实时政：{n} 条（2021–2026，6 个公开来源）")
    print(f"  命中过国考/省考：{in_exam} 条（{in_exam/n*100:.1f}%）")
    print(f"  其中进入申论主题：{in_sl} 条（{in_sl/n*100:.1f}%）")
    print(f"  规则与分类器一致率：{sum(r['agree'] for r in rs)/n*100:.1f}%")
    print("  详见：results/detect_report.html / results/检测报告.md")


def interactive():
    model = D.load_model()
    rows = load_rows()
    print("=" * 72)
    print("  时政 ↔ 考题 ↔ 申论 检测器 · 现场演示")
    print("=" * 72)
    print("视角：我是准备考新闻工作类公务员的学生，用检测器判断时政进没进真题、")
    print("      怎么掌握、怎么写进申论，一步步练出考公能力。")
    print("方法：主题级命中（不编造'某条新闻进了某题'），每条附命中词与来源。")

    while True:
        print("\n" + "-" * 72)
        print("1  从真实时政抽一条，看它进没进国考/省考、进没进申论（推荐）")
        print("2  自己输入一条时政，实时检测")
        print("3  查看 10 类考公主题 ↔ 真题 ↔ 怎么掌握")
        print("4  查看历年国考/省考申论主题真值表")
        print("5  查看全量检测统计")
        print("0  退出")
        choice = input("请输入选项（0-5）：").strip()

        if choice == "1":
            mode = input("抽哪类？a=进入申论的 / b=仅常识或未命中的（对照）：").strip().lower()
            det_path = os.path.join(RESULTS, "detect_results.json")
            hit_ids = set()
            if os.path.exists(det_path):
                hit_ids = {x["stable_id"] for x in json.load(open(det_path, encoding="utf-8"))["results"]
                           if x["in_shenlun"]}
            pool = [r for r in rows if r["stable_id"] in hit_ids] if mode == "a" else \
                   [r for r in rows if r["stable_id"] not in hit_ids]
            if not pool:
                print("该类暂无样本。")
                continue
            import random
            r = random.choice(pool)
            res = D.analyze(r["title"], r["content"], model)
            print(D.format_report(res, r["url"]))

        elif choice == "2":
            title = input("请输入时政标题：").strip()
            if not title:
                print("标题不能为空。")
                continue
            content = input("请输入正文/要点（可留空直接回车）：").strip()
            res = D.analyze(title, content, model)
            print(D.format_report(res))

        elif choice == "3":
            show_topics()
        elif choice == "4":
            show_exam_table()
        elif choice == "5":
            show_stats()
        elif choice == "0":
            print("演示结束。")
            break
        else:
            print("没有这个选项，请重新输入。")


if __name__ == "__main__":
    try:
        interactive()
    except KeyboardInterrupt:
        print("\n已中断演示。")
