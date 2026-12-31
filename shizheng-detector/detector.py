# -*- coding: utf-8 -*-
"""
时政 ↔ 考题 ↔ 申论 检测器（核心）
=================================
回答用户最关心的三个问题：
  1. 这条时政，有没有进入过国考 / 省考的考试题？（行测常识 / 政治理论）
  2. 有没有进入过申论考题？（哪一年、哪类试卷、什么主题与立意）
  3. 它和考题是什么关系？我该如何掌握、解读，并转化为自己的申论与考公能力？

判定方法（诚实、可核验）：
  - 主题归属：规则关键词（对齐真题主题体系，可解释）为主 + 朴素贝叶斯交叉验证
  - 真题命中：把时政关键词对照 exam_topics.json 的公开真题主题 / 常识考点，
    采用「主题级命中」——即该时政所属主题是否进入过真题，不声称某条新闻被原题照搬
  - 每条命中都附公开来源编号（S1–S10），可点原链接核对
"""
import json
import math
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

import topic_classifier as TC
import topic_taxonomy as TT

BASE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE, "results", "topic_model.json")
EXAM = TT.load_exam()


def load_model():
    if not os.path.exists(MODEL_PATH):
        TC.run()
    with open(MODEL_PATH, encoding="utf-8") as f:
        return json.load(f)


def analyze(title, content, model=None, data_type=""):
    """对一条时政做完整检测，返回结构化结果。"""
    model = model or load_model()
    text = f"{title} {content or ''}"
    # 1) 主题归属：规则 + 贝叶斯
    rule_topic = TC.rule_label(title, content or "")
    ml_topic, conf, _ = TC.predict(model, title, content or "")
    topic = TT.topic_by_name(rule_topic)
    # 2) 真题命中（主题级）
    shenlun_hits, changshi_hits = TT.match_exam(rule_topic, text)
    # 按年份去重展示（同一主题可能连续多年考）
    shenlun_unique = {}
    for h in shenlun_hits:
        key = (h["year"], h["exam"], h["paper"], h["theme"])
        if key not in shenlun_unique:
            shenlun_unique[key] = h
    shenlun_hits = sorted(shenlun_unique.values(), key=lambda x: (-x["year"], x["exam"]))

    in_exam = bool(shenlun_hits or changshi_hits)
    in_shenlun = bool(shenlun_hits)
    # 关系类型
    if in_shenlun and changshi_hits:
        relation_level = "双命中（申论 + 常识）"
    elif in_shenlun:
        relation_level = "申论主题命中"
    elif changshi_hits:
        relation_level = "常识考点命中"
    else:
        relation_level = "暂未直接命中（可作储备素材）"

    return {
        "title": title,
        "topic": rule_topic,
        "ml_topic": ml_topic,
        "ml_confidence": conf,
        "agree": rule_topic == ml_topic,
        "data_type": data_type,
        "in_exam": in_exam,
        "in_shenlun": in_shenlun,
        "relation_level": relation_level,
        "relation": topic["relation"],
        "mastery": topic["mastery"],
        "shenlun_use": topic["shenlun_use"],
        "ability": topic["ability"],
        "shenlun_hits": shenlun_hits,
        "changshi_hits": changshi_hits,
    }


def fusion_distribution(model, title, content):
    """规则（对齐真题，为主）+ 朴素贝叶斯（交叉验证）融合的可视化置信度分布。

    返回 11 个主题的 {topic, p}，按 p 降序。权重：0.88 规则 + 0.12 贝叶斯；
    规则权重里标题命中记 3 分、正文命中记 1 分。web_app 与离线单文件版共用此口径。
    """
    text = f"{title} {content or ''}"
    rule = {}
    for name, kws in TC.KEYWORDS.items():
        if not kws:
            rule[name] = 0.0
            continue
        rule[name] = sum(3 if k in (title or "") else 1 for k in kws if k in text)
    rmax = max(rule.values()) or 1.0
    zr = {c: (rule[c] - rmax) / max(1.0, rmax / 5.0) for c in rule}
    _, _, scores = TC.predict(model, title, content or "")
    sv = sorted(scores.values(), reverse=True)
    top, second = sv[0], sv[1] if len(sv) > 1 else sv[0] - 10
    bt = max(2.0, (top - second) / 2.2)
    zb = {c: (scores[c] - top) / bt for c in scores}
    logits = {c: 0.88 * zr[c] + 0.12 * zb[c] for c in rule}
    m = max(logits.values())
    exps = [(c, math.exp(logits[c] - m)) for c in logits]
    tot = sum(e for _, e in exps) or 1.0
    ordered = sorted(exps, key=lambda kv: kv[1], reverse=True)
    return [{"topic": c, "p": round(e / tot, 4)} for c, e in ordered]


def format_report(res, source_url="", show_title=True):
    """把检测结果格式化成可读文本。"""
    lines = []
    lines.append("=" * 72)
    if show_title:
        lines.append(f"时政：{res['title'][:90]}")
    lines.append(f"归属主题：{res['topic']}　（贝叶斯交叉验证：{res['ml_topic']}，"
                 f"{'一致' if res['agree'] else '有分歧，以对齐真题的规则为准'}）")
    lines.append(f"是否进入国考/省考：{'是' if res['in_exam'] else '暂未直接命中'}　｜　"
                 f"是否进入申论：{'是' if res['in_shenlun'] else '暂未直接命中'}　→　{res['relation_level']}")
    lines.append("-" * 72)
    if res["changshi_hits"]:
        lines.append("【行测常识/政治理论命中】")
        for h in res["changshi_hits"]:
            src = TT.source_by_id(h["source"], EXAM)
            lines.append(f"  · {h['topic']}（{h['years']}；{h['note']}｜来源 {h['source']} {src.get('name','')}）")
    if res["shenlun_hits"]:
        lines.append("【申论真题命中（主题级）】")
        for h in res["shenlun_hits"][:6]:
            src = TT.source_by_id(h["source"], EXAM)
            lines.append(f"  · {h['year']} {h['exam']}·{h['paper']}：《{h['theme']}》")
            lines.append(f"      命中词：{'、'.join(h['matched'])}｜立意：{h['stance']}｜领域：{h['field']}｜来源 {h['source']}")
        if len(res["shenlun_hits"]) > 6:
            lines.append(f"  …另有 {len(res['shenlun_hits']) - 6} 条同类真题")
    if not res["in_exam"]:
        lines.append("【真题对照】该主题暂无已核实的公开真题直接命中，建议作时政储备与背景了解。")
    lines.append("-" * 72)
    lines.append(f"① 时政与考题的关系：{res['relation']}")
    lines.append(f"② 我该如何掌握：{res['mastery']}")
    lines.append(f"③ 怎么转化为申论能力：{res['shenlun_use']}")
    lines.append(f"④ 对应培养能力：{res['ability']}")
    if source_url:
        lines.append(f"⑤ 原文链接：{source_url}")
    lines.append("=" * 72)
    return "\n".join(lines)


if __name__ == "__main__":
    model = load_model()
    demo = ("以美丽中国建设全面推进人与自然和谐共生的现代化",
            "新时代生态文明建设的重大部署，推动绿色发展，促进人与自然和谐共生，"
            "扎实推进双碳目标，建设美丽中国，把绿水青山转化为金山银山。")
    print(format_report(analyze(demo[0], demo[1], model)))
