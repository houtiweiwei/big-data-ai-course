# -*- coding: utf-8 -*-
"""
未来考题方向预测（备考优先级研判，非押题）
========================================
诚实边界：
  - 不声称"预测某年某道原题"，那是编造；
  - 只基于三样可核验的真实数据做「备考优先级」研判：
      ① 历年真题主题命中次数与年份（exam_topics.json，公开可查）
      ② 近 3 年是否持续在考（趋势）
      ③ 当年政策时政密度（effective_shizheng.csv，真实采集）
  - 每个结论都附真题年份、时政条数与依据，老师问起来经得起核对。
  - 每年「年度更新」后重跑本模块，预测随新真题、新时政自动滚动更新。
"""
import csv
import datetime as dt
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

import topic_taxonomy as TT
import topic_classifier as TC

BASE = os.path.dirname(os.path.abspath(__file__))
EFF = os.path.join(BASE, "data", "effective_shizheng.csv")
OUT = os.path.join(BASE, "results", "forecast.json")
CURRENT_YEAR = dt.date.today().year


def load_rows():
    with open(EFF, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def build():
    rows = load_rows()
    exam = TT.load_exam()
    years = sorted({t["year"] for t in exam["shenlun_themes"]})
    recent_start = max(years) - 2  # 近 3 年，如 2024–2026
    early_end = recent_start - 1

    # 统计每条真实时政的规则主题归属与年份
    topic_news = {}
    for t in TT.TOPICS:
        topic_news[t["name"]] = {"total": 0, "recent": 0}
    for r in rows:
        name = TC.rule_label(r.get("title", ""), r.get("content", ""))
        y = r.get("year", "") or str(r.get("publish_date", ""))[:4]
        if name in topic_news:
            topic_news[name]["total"] += 1
            if y.isdigit() and int(y) >= recent_start:
                topic_news[name]["recent"] += 1

    items = []
    for t in TT.TOPICS:
        name = t["name"]
        if name == "综合时政与其他":
            continue  # 兜底类不做方向预测
        shen, chang = TT.match_exam(name)
        shen_unique = {}
        for h in shen:
            key = (h["year"], h["exam"], h["paper"], h["theme"])
            shen_unique[key] = h
        shen = sorted(shen_unique.values(), key=lambda x: (-x["year"], x["exam"]))
        shen_years = sorted({h["year"] for h in shen})
        cnt = len(shen)
        recent_cnt = sum(1 for y in shen_years if y >= recent_start)
        early_cnt = sum(1 for y in shen_years if y <= early_end)
        news = topic_news.get(name, {"total": 0, "recent": 0})

        # 可解释热度分（满分 100）：真题覆盖面 + 近3年持续度 + 政策密度
        score_exam = min(45, cnt * 7)
        score_recent = min(25, recent_cnt * 9)
        score_policy = min(20, round(news["recent"] / 12.0, 1) * 4)  # 近3年时政密度
        score_chang = min(10, len(chang) * 5)
        score = round(score_exam + score_recent + score_policy + score_chang, 1)

        # 趋势判定
        if recent_cnt > early_cnt:
            trend = "上升"
        elif recent_cnt < early_cnt:
            trend = "回落"
        else:
            trend = "持平"

        # 备考优先级
        if score >= 55:
            level = "高热必背"
        elif score >= 38:
            level = "重点跟进"
        elif score >= 22:
            level = "稳定常考"
        else:
            level = "关注储备"

        # 依据（全部可核验）
        basis = []
        if shen_years:
            basis.append(f"申论真题命中 {cnt} 次，覆盖 {', '.join(str(y) for y in shen_years)} 年")
        else:
            basis.append("暂无已核实的申论真题直接命中")
        if recent_cnt:
            basis.append(f"近 3 年（{recent_start}–{max(years)}）考过 {recent_cnt} 次")
        if chang:
            basis.append(f"行测常识/政治理论 {len(chang)} 类考点常考")
        basis.append(f"真实时政库中该主题 {news['total']} 条、近 3 年 {news['recent']} 条")

        items.append({
            "name": name,
            "level": level,
            "trend": trend,
            "score": score,
            "score_parts": {"真题覆盖": score_exam, "近3年持续": score_recent,
                            "政策密度": score_policy, "常识考点": score_chang},
            "shenlun_count": cnt,
            "shenlun_years": shen_years,
            "recent_count": recent_cnt,
            "changshi_count": len(chang),
            "news_total": news["total"],
            "news_recent": news["recent"],
            "basis": basis,
            "relation": t["relation"],
            "mastery": t["mastery"],
            "shenlun_use": t["shenlun_use"],
            "ability": t["ability"],
            "top_exams": [
                f"{h['year']} {h['exam']}·{h['paper']}《{h['theme']}》"
                for h in shen[:4]
            ],
        })

    items.sort(key=lambda x: (-x["score"], x["name"]))
    for i, it in enumerate(items, 1):
        it["rank"] = i

    result = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "current_year": CURRENT_YEAR,
        "forecast_year": CURRENT_YEAR + 1,
        "exam_year_span": f"{min(years)}–{max(years)}",
        "recent_span": f"{recent_start}–{max(years)}",
        "shenlun_total": len(exam["shenlun_themes"]),
        "shizheng_total": len(rows),
        "disclaimer": (
            "本预测是「备考优先级研判」，不是押题：基于公开可核验的历年真题主题频次、"
            "近 3 年趋势与真实时政政策密度加权计算，不预测也不声称命中未来某一道具体考题。"
            "每年补充新真题、自动采集新时政后重跑，结论会随之滚动更新。"
        ),
        "levels": ["高热必背", "重点跟进", "稳定常考", "关注储备"],
        "items": items,
        "top3": [it["name"] for it in items[:3]],
        "rising": [it["name"] for it in items if it["trend"] == "上升"],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return result


def summary_text(res):
    lines = ["=" * 68,
             f"  未来考题方向预测（面向 {res['forecast_year']} 年备考 · 非押题）",
             "=" * 68,
             f"  依据：{res['exam_year_span']} 公开真题 {res['shenlun_total']} 条 + "
             f"真实时政 {res['shizheng_total']} 条",
             "-" * 68]
    for it in res["items"]:
        flag = {"上升": "↑", "回落": "↓", "持平": "→"}[it["trend"]]
        lines.append(f"  {it['rank']:>2}. [{it['level']}] {it['name']}　热度 {it['score']} "
                     f"{flag}{it['trend']}")
        lines.append(f"      依据：{'；'.join(it['basis'][:3])}")
    lines.append("-" * 68)
    lines.append("  ★ 最值得投入的前 3 个方向：" + "、".join(res["top3"]))
    lines.append("  说明：" + res["disclaimer"])
    lines.append("=" * 68)
    return "\n".join(lines)


if __name__ == "__main__":
    r = build()
    print(summary_text(r))
    print("已写入:", OUT)
