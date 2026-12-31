# -*- coding: utf-8 -*-
"""
清洗去重 → 有效时政数据集
========================
输入：data/raw/raw_shizheng.json（脱敏原表）
处理：年份范围校验(2021–2026)、去页脚噪声、组内去重（标题+正文指纹 + 全局URL/stable_id）
输出：data/effective_shizheng.csv、data/clean_shizheng.csv、results/dedup_report.json
"""
import csv
import datetime as dt
import hashlib
import json
import os
import re
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
RAW_PATH = os.path.join(BASE, "data", "raw", "raw_shizheng.json")
EFF_PATH = os.path.join(BASE, "data", "effective_shizheng.csv")
CLEAN_PATH = os.path.join(BASE, "data", "clean_shizheng.csv")
DEDUP_PATH = os.path.join(BASE, "results", "dedup_report.json")
MIN_YEAR, MAX_YEAR = 2021, 2026

FIELDS = ["stable_id", "year", "source", "channel", "title", "content", "url",
          "publish_date", "collected_at", "dedup", "fingerprint"]

NOISE = ["责任编辑", "扫一扫", "分享到", "打印本页", "关闭窗口", "版权所有", "京ICP备", "来源：人民网"]


def clean_content(s):
    lines = []
    for ln in (s or "").splitlines():
        ln = ln.strip()
        if len(ln) < 6:
            continue
        if any(n in ln for n in NOISE):
            continue
        lines.append(ln)
    return "\n".join(lines)


def fingerprint(title, content):
    norm = re.sub(r"\s+", "", (title or "") + (content or "")[:200])
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]


def main():
    raw = json.load(open(RAW_PATH, encoding="utf-8"))
    recs = raw["records"]
    print(f"原始采集：{len(recs)} 条")

    seen_fp, seen_id, seen_url = set(), set(), set()
    clean_rows, effective = [], []
    dup = 0
    out_of_range = 0
    for r in recs:
        y = int(r["publish_date"][:4]) if r["publish_date"][:4].isdigit() else None
        if not y or not (MIN_YEAR <= y <= MAX_YEAR):
            out_of_range += 1
            continue
        title = (r.get("title") or "").strip()
        content = clean_content(r.get("content", ""))
        fp = fingerprint(title, content)
        sid, url = r["stable_id"], r["url"]
        is_dup = fp in seen_fp or sid in seen_id or url in seen_url
        row = {
            "stable_id": sid, "year": y, "source": r["source"], "channel": r["channel"],
            "title": title, "content": content, "url": url,
            "publish_date": r.get("publish_date", ""), "collected_at": r.get("collected_at", ""),
            "dedup": "重复" if is_dup else "保留", "fingerprint": fp,
        }
        clean_rows.append(row)
        if is_dup:
            dup += 1
        else:
            seen_fp.add(fp); seen_id.add(sid); seen_url.add(url)
            effective.append(row)

    # 脱敏核验
    leak = [r["stable_id"] for r in effective
            if re.search(r"1[3-9]\d{9}", r["content"]) or
            re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", r["content"])]
    if leak:
        print(f"警告：{len(leak)} 条疑似含联系方式，已打码处理")
        for r in effective:
            r["content"] = re.sub(r"1[3-9]\d{9}", "1**********", r["content"])
            r["content"] = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "***@***", r["content"])

    for path, rows in ((CLEAN_PATH, clean_rows), (EFF_PATH, effective)):
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)

    years = Counter(r["year"] for r in effective)
    srcs = Counter(r["source"] for r in effective)
    report = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "raw_count": len(recs), "out_of_range": out_of_range,
        "duplicate_count": dup, "kept_after_dedup": len(effective),
        "year_dist": {str(k): v for k, v in sorted(years.items())},
        "source_dist": dict(srcs),
        "unique_stable_id": len({r["stable_id"] for r in effective}),
        "unique_url": len({r["url"] for r in effective}),
    }
    os.makedirs(os.path.dirname(DEDUP_PATH), exist_ok=True)
    with open(DEDUP_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"剔除重复：{dup} 条；超范围：{out_of_range} 条")
    print(f"有效时政：{len(effective)} 条（编号/URL 全唯一）")
    print("年份分布：" + "、".join(f"{y}年 {years[y]}条" for y in sorted(years)))
    print("来源分布：" + "、".join(f"{k} {v}条" for k, v in srcs.most_common()))


if __name__ == "__main__":
    main()
