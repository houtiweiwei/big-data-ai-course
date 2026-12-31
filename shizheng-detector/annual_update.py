# -*- coding: utf-8 -*-
"""
年度自动更新（长期使用 · 数据容量扩充与滚动预测）
==============================================
每年运行一次（双击「年度更新.bat」或命令行 python annual_update.py）：

  ① 真题补录：读取「真题补充.csv」（用户每年考后手填的新真题主题），
     去重后并入 exam_topics.json 真值库 —— 绝不自动编造真题。
  ② 自动采集：按新年份抓当年真实时政（人民网重要讲话库/时政、新华网、政府网），
     与脱敏原表按 stable_id/URL 合并去重，只增不删。
  ③ 全链重算：清洗去重 → 重训分类器 → 全量检测 → 未来方向预测 →
     重建离线保存版与预测页 → 45 项验证 → 同步桌面副本 → 出年度更新报告。

诚实边界：
  - 新时政：可自动抓取扩充（需联网；断网时保留现有数据并如实提示）。
  - 新真题：无官方可自动抓取的结构化题库，必须由用户核对后填入「真题补充.csv」。
  - 预测：始终是基于已核实真题+真实时政的「备考优先级研判」，非押题。
"""
import argparse
import csv
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
DESK = os.path.join(os.path.expanduser("~"), "Desktop")
RAW = os.path.join(BASE, "data", "raw", "raw_shizheng.json")
EXAM_PATH = os.path.join(BASE, "exam_topics.json")
EXAM_ADD = os.path.join(BASE, "真题补充.csv")
REPORT = os.path.join(BASE, "results", "年度更新报告.md")
PY = sys.executable


def banner(msg):
    print("\n" + "=" * 68)
    print("  " + msg)
    print("=" * 68)


def step(title):
    print("\n" + "-" * 68)
    print("  " + title)
    print("-" * 68)


def run_script(name):
    p = subprocess.run([PY, os.path.join(BASE, name)], cwd=BASE,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       encoding="utf-8", errors="replace")
    out = p.stdout.strip()
    # 打印最后几行，保持现场清爽
    lines = [l for l in out.splitlines() if l.strip()]
    for l in lines[-6:]:
        print("  " + l)
    if p.returncode != 0:
        print(f"  [警告] {name} 返回码 {p.returncode}")
        if lines:
            print("  " + lines[-1])
    return p.returncode == 0


# ---------- ① 真题补录（用户手填，绝不自动编造） ----------
def merge_exam_additions():
    if not os.path.exists(EXAM_ADD):
        return 0
    exam = json.load(open(EXAM_PATH, encoding="utf-8"))
    existing = {(t["year"], t["exam"], t["paper"], t["theme"]) for t in exam["shenlun_themes"]}
    added = []
    with open(EXAM_ADD, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not (r.get("year") or "").strip() or not (r.get("theme") or "").strip():
                continue
            try:
                y = int(r["year"])
            except ValueError:
                continue
            key = (y, r.get("exam", "").strip(), r.get("paper", "").strip(), r["theme"].strip())
            if key in existing:
                continue
            kws = [k.strip() for k in (r.get("keywords") or "").split("、") if k.strip()]
            src = (r.get("source") or "U1").strip()
            item = {
                "year": y, "exam": r.get("exam", "").strip(), "paper": r.get("paper", "").strip(),
                "theme": r["theme"].strip(), "field": r.get("field", "").strip(),
                "keywords": kws, "stance": r.get("stance", "").strip(), "source": src,
            }
            exam["shenlun_themes"].append(item)
            existing.add(key)
            added.append(item)
    if added:
        # 确保用户补充来源在 sources 里登记
        if not any(s["id"] == "U1" for s in exam["sources"]):
            exam["sources"].append({
                "id": "U1", "name": "用户核对补充的公开真题（真题补充.csv）",
                "url": "https://www.chinagwy.org/",
            })
        exam["shenlun_themes"].sort(key=lambda t: (t["year"], t["exam"], t["paper"]))
        json.dump(exam, open(EXAM_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return len(added)


# ---------- ② 自动采集当年新时政（复用采集脚本，合并去重） ----------
def collect_new_year(year, max_fetch):
    import collect_shizheng as C
    raw = json.load(open(RAW, encoding="utf-8"))
    records = raw["records"]
    seen_id = {r["stable_id"] for r in records}
    seen_url = {r["url"] for r in records}
    before = len(records)

    # 只取新年份的权威时政索引（重要讲话库按年分页 + 人民网时政 + 新华网 + 政府网）
    C.MAX_YEAR = year
    idx_j = C.index_jhsjk()
    idx = [(u, "", "人民网·重要讲话数据库", "时政", yr) for (u, _, s, c, yr) in idx_j if yr == year]
    try:
        idx += [(u, t, s, c) for (u, t, s, c) in C.index_people_politics() if C.url_year(u) == year]
        idx += [(u, t, s, c) for (u, t, s, c) in C.index_xinhua_politics() if C.url_year(u) == year]
    except Exception as e:
        print(f"  [提示] 部分索引抓取失败（不影响已有数据）：{str(e)[:70]}")

    got = 0
    for item in idx:
        if got >= max_fetch:
            break
        try:
            if len(item) == 5:
                url, _, source, channel, yr = item
                if C.stable_id(url) in seen_id or url in seen_url:
                    continue
                rec = C.fetch_jhsjk(url, source, channel, yr)
            else:
                url, title, source, channel = item
                if C.stable_id(url) in seen_id or url in seen_url:
                    continue
                rec = C.fetch_article(url, title, source, channel)
            if not rec or rec["stable_id"] in seen_id or rec["url"] in seen_url:
                continue
            # 只收当年发布
            y = int(rec["publish_date"][:4]) if rec["publish_date"][:4].isdigit() else 0
            if y != year:
                continue
            records.append(rec)
            seen_id.add(rec["stable_id"])
            seen_url.add(rec["url"])
            got += 1
        except Exception:
            continue

    raw["records"] = records
    raw["count"] = len(records)
    raw["generated_at"] = dt.datetime.now().isoformat(timespec="seconds")
    raw["scope"] = f"2021–{year} 真实时政新闻/政策"
    json.dump(raw, open(RAW, "w", encoding="utf-8"), ensure_ascii=False)
    return got, before, len(records)


def sync_desktop():
    """把更新后的离线版与预测页同步到桌面。"""
    names = ["时政检测器·离线保存版.html", "未来考题方向预测.html"]
    done = []
    for n in names:
        src = os.path.join(BASE, n)
        dst = os.path.join(DESK, n)
        if os.path.exists(src):
            shutil.copy2(src, dst)
            done.append(n)
    return done


def write_report(year, exam_added, news_added, raw_before, raw_after, eff_count, top3, forecast_at):
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# 年度更新报告（{now}）", "",
        f"本次面向 **{year} 年** 做数据扩充与方向滚动更新。", "",
        "## 一、本次更新了什么", "",
        f"| 项目 | 结果 |",
        f"|---|---|",
        f"| 真题补录（`真题补充.csv` 手动核对） | 新增 {exam_added} 条 |",
        f"| 自动采集当年真实时政 | 新增 {news_added} 条 |",
        f"| 脱敏原表 | {raw_before} → {raw_after} 条（只增不删、编号与 URL 唯一） |",
        f"| 清洗后有效时政 | {eff_count} 条 |",
        f"| 未来备考方向 Top3 | {'、'.join(top3)} |",
        "",
        "## 二、诚实说明（老师问起来经得起查）", "",
        "- **时政数据**：每年可自动抓取扩充真实、可溯源的新时政，附稳定编号、采集时间、原文 URL。",
        "- **真题数据**：没有官方可自动抓取的结构化题库，因此**不自动编造真题**；"
        "每年考后请把核实到的新申论主题填入 `真题补充.csv`，本程序会自动并入真值库并重算预测。",
        "- **未来预测**：是基于「真题频次 + 近 3 年趋势 + 政策时政密度」的**备考优先级研判，不是押题**，"
        "每条附真题年份与依据，可自行核对。",
        "",
        f"预测明细见 `未来考题方向预测.html` 或 `results/forecast.json`（更新于 {forecast_at}）。",
    ]
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return REPORT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--max-fetch", type=int, default=60, help="当年新抓正文上限")
    args = ap.parse_args()
    year = args.year

    banner(f"年度自动更新 · 面向 {year} 年备考")

    step("① 真题补录（读取 真题补充.csv，仅合并用户核对的新真题）")
    exam_added = merge_exam_additions()
    print(f"  真题补录：新增 {exam_added} 条"
          + ("（提示：考后把新真题填进「真题补充.csv」再跑，程序会自动并入）" if exam_added == 0 else ""))

    step(f"② 自动采集 {year} 年真实时政（联网；断网则保留现有数据）")
    try:
        news_added, raw_before, raw_after = collect_new_year(year, args.max_fetch)
        print(f"  新增 {news_added} 条；脱敏原表 {raw_before} → {raw_after} 条")
    except Exception as e:
        print(f"  [提示] 采集未完成（{str(e)[:80]}），保留现有数据继续重算")
        raw = json.load(open(RAW, encoding="utf-8"))
        news_added, raw_before, raw_after = 0, len(raw["records"]), len(raw["records"])

    # 让清洗脚本的年份上限覆盖到今年
    import clean_shizheng as CS
    CS.MAX_YEAR = max(CS.MAX_YEAR, year)

    step("③ 清洗去重")
    run_script("clean_shizheng.py")
    eff = list(csv.DictReader(open(os.path.join(BASE, "data", "effective_shizheng.csv"),
                                    encoding="utf-8-sig")))
    eff_count = len(eff)

    step("④ 重训主题分类器")
    run_script("topic_classifier.py")

    step("⑤ 全量检测")
    run_script("detect_report.py")

    step("⑥ 重新计算未来考题方向预测")
    run_script("forecast.py")

    step("⑦ 重建离线保存版 + 预测页")
    ok1 = run_script("build_offline.py")
    ok2 = run_script("build_forecast.py")

    step("⑧ 现场验证（45 项）")
    run_script("verify.py")

    step("⑨ 同步桌面副本")
    done = sync_desktop()
    print("  已同步到桌面：" + "、".join(done))

    fc = json.load(open(os.path.join(BASE, "results", "forecast.json"), encoding="utf-8"))
    rp = write_report(year, exam_added, news_added, raw_before, raw_after,
                      eff_count, fc["top3"], fc["generated_at"][:10])

    banner("年度更新完成")
    print(f"  有效时政 {eff_count} 条 · 备考方向 Top3：{'、'.join(fc['top3'])}")
    print(f"  更新报告：{rp}")
    print("  桌面「时政检测器·离线保存版.html」已含最新数据与未来方向预测。")
    print("  提醒：每年考后把新真题填进「真题补充.csv」，再双击「年度更新.bat」即可。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
