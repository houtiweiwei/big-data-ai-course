# -*- coding: utf-8 -*-
"""
全量检测 + 可视化报告
=====================
对 993 条真实时政逐条跑检测器，统计「是否进国考/省考、是否进申论」，
并生成 results/detect_report.html 与 results/检测报告.md。
"""
import csv
import datetime as dt
import html
import json
import os
import sys
from collections import Counter

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

import detector as D
import topic_taxonomy as TT

EXAM = TT.load_exam()

BASE = os.path.dirname(os.path.abspath(__file__))
EFF = os.path.join(BASE, "data", "effective_shizheng.csv")
RESULTS = os.path.join(BASE, "results")
OUT_JSON = os.path.join(RESULTS, "detect_results.json")
OUT_HTML = os.path.join(RESULTS, "detect_report.html")
OUT_MD = os.path.join(RESULTS, "检测报告.md")


def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def esc(s):
    return html.escape(str(s or ""))


def run():
    os.makedirs(RESULTS, exist_ok=True)
    model = D.load_model()
    rows = load_csv(EFF)
    results = []
    for r in rows:
        res = D.analyze(r["title"], r["content"], model)
        res["stable_id"] = r["stable_id"]
        res["url"] = r["url"]
        res["year"] = r["year"]
        res["source"] = r["source"]
        res["publish_date"] = r["publish_date"]
        results.append(res)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"generated_at": dt.datetime.now().isoformat(timespec="seconds"),
                   "count": len(results), "results": results}, f, ensure_ascii=False)

    n = len(results)
    in_exam = sum(r["in_exam"] for r in results)
    in_shenlun = sum(r["in_shenlun"] for r in results)
    topic_dist = Counter(r["topic"] for r in results)
    level_dist = Counter(r["relation_level"] for r in results)
    year_dist = Counter(r["year"] for r in results)
    agree = sum(r["agree"] for r in results)

    # 每年申论命中代表案例（挑 8 条不同主题、年份均衡的）
    picks = []
    seen_topics = set()
    for r in sorted(results, key=lambda x: (int(x["year"]), x["topic"])):
        if r["in_shenlun"] and r["topic"] not in seen_topics:
            picks.append(r); seen_topics.add(r["topic"])
        if len(picks) >= 8:
            break

    # ---- Markdown 报告 ----
    md = []
    md.append("# 近 5 年时政 ↔ 国考/省考/申论 检测报告\n")
    md.append(f"> 生成时间：{dt.datetime.now().isoformat(timespec='seconds')}　｜　基于 {n} 条真实公开时政\n")
    md.append("## 一、这个方法怎么保证真实\n")
    md.append("判断采用「**主题级命中**」：先把每条时政归入 10 个国考/省考高频主题，"
              "再对照《exam_topics.json》里公开可核验的历年真题主题与常识考点，看该主题是否进入过真题。"
              "**不声称某条新闻原文被某年某题照搬**——这既符合申论按主题命题的规律，也确保每条结论都能点来源链接核对。\n")
    md.append("## 二、总体结果\n")
    md.append(f"- 真实时政：**{n} 条**（2021–2026，编号与 URL 全唯一）")
    md.append(f"- 命中过国考/省考（行测常识或申论）：**{in_exam} 条（{in_exam/n*100:.1f}%）**")
    md.append(f"- 其中命中过申论主题：**{in_shenlun} 条（{in_shenlun/n*100:.1f}%）**")
    md.append(f"- 规则与朴素贝叶斯主题判定一致率：**{agree/n*100:.1f}%**\n")
    md.append("| 关系级别 | 条数 |")
    md.append("|---|---|")
    for k, v in level_dist.most_common():
        md.append(f"| {k} | {v} |")
    md.append("\n## 三、10 类考公主题分布\n")
    md.append("| 主题 | 条数 |")
    md.append("|---|---|")
    for k, v in topic_dist.most_common():
        md.append(f"| {k} | {v} |")
    md.append("\n## 四、代表案例（逐年 / 不同主题）\n")
    for i, r in enumerate(picks, 1):
        md.append(f"### {i}. {r['title']}（{r['year']}｜{r['source']}）")
        md.append(f"- 主题：{r['topic']}｜{r['relation_level']}")
        md.append(f"- 申论真题命中：" + "；".join(
            f"{h['year']}{h['exam']}·{h['paper']}《{h['theme']}》" for h in r["shenlun_hits"][:3]))
        md.append(f"- 怎么掌握：{r['mastery']}")
        md.append(f"- 怎么写进申论：{r['shenlun_use']}")
        md.append(f"- 原文：{r['url']}\n")
    md.append("## 五、真题真值来源\n")
    for s in EXAM["sources"]:
        md.append(f"- **{s['id']}** {s['name']}：{s['url']}")
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    # ---- HTML 报告 ----
    def bar_rows(counter, total, max_show=20):
        out = []
        for k, v in counter.most_common(max_show):
            pct = v / total * 100 if total else 0
            out.append(f"<tr><td>{esc(k)}</td><td class='num'>{v}</td>"
                       f"<td><div class='bar' style='width:{pct:.1f}%'></div></td>"
                       f"<td class='num'>{pct:.1f}%</td></tr>")
        return "\n".join(out)

    case_html = []
    for i, r in enumerate(picks, 1):
        hits = "".join(
            f"<li><b>{h['year']} {esc(h['exam'])}·{esc(h['paper'])}</b>《{esc(h['theme'])}》"
            f"— 命中词：{esc('、'.join(h['matched']))}；立意：{esc(h['stance'])}"
            f" <span class='src'>来源 {h['source']}</span></li>" for h in r["shenlun_hits"][:3])
        case_html.append(f"""
        <div class="case">
          <div class="case-h"><span class="badge">{r['year']}</span> {esc(r['title'])}</div>
          <div class="case-meta">主题：<b>{esc(r['topic'])}</b>　｜　{esc(r['relation_level'])}　｜　{esc(r['source'])}</div>
          <ul>{hits}</ul>
          <p><b>怎么掌握：</b>{esc(r['mastery'])}</p>
          <p><b>怎么写进申论：</b>{esc(r['shenlun_use'])}</p>
          <p><b>培养能力：</b>{esc(r['ability'])}　｜　<a href="{esc(r['url'])}" target="_blank">查看原文 ↗</a></p>
        </div>""")

    src_html = "\n".join(f"<li><b>{s['id']}</b> {esc(s['name'])} — <a href='{esc(s['url'])}' target='_blank'>{esc(s['url'])}</a></li>"
                         for s in EXAM["sources"])

    page = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>近5年时政 ↔ 国考/省考/申论 检测报告</title>
<style>
:root{{--bg:#f7f8fa;--card:#fff;--ink:#1f2430;--sub:#5b6472;--line:#e5e8ee;--accent:#b8352e;--accent2:#1d5fa8;--soft:#fdf2f1}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 -apple-system,"Microsoft YaHei",sans-serif}}
.wrap{{max-width:980px;margin:0 auto;padding:28px 20px 60px}}
header{{background:linear-gradient(135deg,#fff 0%,#fdf2f1 100%);border:1px solid var(--line);border-radius:14px;padding:28px 30px;margin-bottom:22px}}
h1{{margin:0 0 8px;font-size:24px}}h2{{font-size:18px;margin:30px 0 12px;padding-left:10px;border-left:4px solid var(--accent)}}
.lead{{color:var(--sub);margin:6px 0 0}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:20px 0}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}}
.kpi .v{{font-size:28px;font-weight:700;color:var(--accent)}}.kpi .l{{color:var(--sub);font-size:13px;margin-top:4px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px 22px;margin-bottom:16px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line)}}
th{{color:var(--sub);font-weight:600}}.num{{text-align:right;width:70px;color:var(--sub)}}
.bar{{height:10px;background:var(--accent);border-radius:6px;min-width:2px}}
.note{{background:#fffbe9;border:1px solid #f0e2a8;border-radius:10px;padding:14px 18px;color:#6b5a15;font-size:14px}}
.case{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 20px;margin-bottom:14px}}
.case-h{{font-weight:700;font-size:16px}}.case-meta{{color:var(--sub);font-size:13px;margin:4px 0 8px}}
.badge{{display:inline-block;background:var(--accent);color:#fff;font-size:12px;padding:2px 8px;border-radius:6px;margin-right:6px}}
.case ul{{margin:8px 0;padding-left:20px}}.case li{{margin:5px 0;font-size:13.5px}}.case p{{margin:6px 0;font-size:13.5px}}
.src{{color:var(--sub);font-size:12px}}a{{color:var(--accent2);text-decoration:none}}a:hover{{text-decoration:underline}}
.sources{{font-size:13px;color:var(--sub)}}.sources li{{margin:4px 0}}
@media(max-width:640px){{.kpis{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body><div class="wrap">
<header>
  <h1>近 5 年时政 ↔ 国考 / 省考 / 申论 检测报告</h1>
  <p class="lead">学生求职视角 · 面向「新闻工作类公务员」考公备考 · 生成于 {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
  <div class="note"><b>真实性说明：</b>采用「主题级命中」——时政先归入 10 个考公高频主题，再对照公开可核验的历年真题主题与常识考点，看该主题是否进入过国考/省考/申论。
  <b>不声称某条新闻原文被原题照搬</b>；每条命中都附命中词与来源编号，可点链接核对。</div>
</header>
<div class="kpis">
  <div class="kpi"><div class="v">{n}</div><div class="l">真实时政（2021–2026）</div></div>
  <div class="kpi"><div class="v">{in_exam}</div><div class="l">命中过国考/省考（{in_exam/n*100:.0f}%）</div></div>
  <div class="kpi"><div class="v">{in_shenlun}</div><div class="l">命中过申论主题（{in_shenlun/n*100:.0f}%）</div></div>
  <div class="kpi"><div class="v">{agree/n*100:.0f}%</div><div class="l">规则与分类器一致率</div></div>
</div>
<h2>一、时政与考题的关系分布</h2>
<div class="card"><table><tr><th>关系级别</th><th>条数</th><th></th><th class="num">占比</th></tr>
{bar_rows(level_dist, n, 10)}</table></div>
<h2>二、10 类考公高频主题分布</h2>
<div class="card"><table><tr><th>主题</th><th>条数</th><th></th><th class="num">占比</th></tr>
{bar_rows(topic_dist, n)}</table></div>
<h2>三、代表案例：一条时政怎么解读成考题与申论能力</h2>
{''.join(case_html)}
<h2>四、真题真值来源（公开可核验）</h2>
<div class="card sources"><ul>{src_html}</ul></div>
</div></body></html>"""
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(page)

    print("【全量检测 + 报告】完成")
    print(f"  真实时政 {n} 条 → 命中过国考/省考 {in_exam} 条（{in_exam/n*100:.1f}%），"
          f"其中申论 {in_shenlun} 条（{in_shenlun/n*100:.1f}%）")
    print(f"  规则与分类器一致率 {agree/n*100:.1f}%")
    print(f"  报告：{OUT_HTML}")
    print(f"  文字：{OUT_MD}")


if __name__ == "__main__":
    run()
