# -*- coding: utf-8 -*-
"""
采集近 5 年（2021–2026）真实时政新闻 / 政策（纯 Python 标准库）
================================================================
数据来源（全部公开可溯源）：
  1. 中国政府网·政策文件库（zhengce/xxgk）  —— 覆盖 2021–2026 历年
  2. 人民网·时政频道（politics.people.com.cn）—— 近期时政
  3. 新华网·时政（news.cn/politics）        —— 近期时政
  4. 复用旧项目已抓好的真实新闻/政策原表（同为公开来源，含完整原文与 URL）

每条保留：stable_id、标题、正文、来源、栏目、原文 URL、发布日期、采集时间。
脱敏：正文中的手机号 / 邮箱打码。
输出：data/raw/raw_shizheng.json（脱敏原表）
"""
import datetime as dt
import hashlib
import html
import json
import os
import random
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
RAW_PATH = os.path.join(BASE, "data", "raw", "raw_shizheng.json")
OLD_RAW = os.path.join(os.path.dirname(BASE), "news-classifier", "data", "raw", "raw_jobs_data.json")
MIN_YEAR, MAX_YEAR = 2021, 2026
MAX_NEW_FETCH = 70  # 补充抓取上限，控制耗时
MAX_JHSJK_PER_YEAR = 24  # 重要讲话库每年抓取篇数（按年份分页）

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/122.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def fetch(url, retries=3, timeout=16):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            resp = urllib.request.urlopen(req, timeout=timeout, context=CTX)
            raw = resp.read()
            enc = "utf-8"
            m = re.search(rb'charset=["\']?([\w-]+)', raw[:2000], re.I)
            if m:
                enc = m.group(1).decode("ascii", "ignore")
            return raw.decode(enc, "ignore")
        except Exception:
            if i < retries - 1:
                time.sleep(0.4 * (i + 1) + random.random() * 0.3)
    return None


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def extract_paragraphs(page):
    page = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S | re.I)
    paras = re.findall(r"<p[^>]*>(.*?)</p>", page, re.S | re.I)
    out = []
    for p in paras:
        t = re.sub(r"\s+", " ", strip_tags(p)).strip()
        if len(t) >= 12 and "http" not in t[:40]:
            out.append(t)
    return "\n".join(out)


def extract_title(page):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S | re.I) or \
        re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    return strip_tags(m.group(1)).split("_")[0].strip() if m else ""


def desensitize(s):
    s = re.sub(r"1[3-9]\d{9}", "1**********", s)
    s = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "***@***", s)
    return s


def stable_id(url):
    return "SZ-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]


def url_year(url):
    m = re.search(r"/(20\d{2})", url)
    return int(m.group(1)) if m else None


def make_record(url, title, content, source, channel, publish_date=""):
    title = desensitize((title or "").strip())
    content = desensitize((content or "").strip())
    if not title or len(content) < 40:
        return None
    y = url_year(url) or (int(publish_date[:4]) if publish_date[:4].isdigit() else None)
    if not y or not (MIN_YEAR <= y <= MAX_YEAR):
        return None
    return {
        "stable_id": stable_id(url),
        "source": source,
        "channel": channel,
        "title": title,
        "content": content,
        "url": url,
        "publish_date": publish_date or f"{y}-01-01",
        "collected_at": dt.datetime.now().isoformat(timespec="seconds"),
    }


def index_gov_xxgk():
    """中国政府网政策文件库：历年政策链接（覆盖 2021–2026）。"""
    page = fetch("https://www.gov.cn/zhengce/xxgk/index.htm")
    if not page:
        return []
    items = re.findall(r'<a[^>]+href=["\']([^"\']*?20\d{2}[^"\']*?\.htm)["\'][^>]*>(.*?)</a>', page, re.S)
    out, seen = [], set()
    for url, title in items:
        if url.startswith("/"):
            url = "https://www.gov.cn" + url
        elif not url.startswith("http"):
            url = "https://www.gov.cn/" + url.lstrip("/")
        t = strip_tags(title)
        y = url_year(url)
        if t and len(t) >= 6 and y and MIN_YEAR <= y <= MAX_YEAR and url not in seen:
            seen.add(url)
            out.append((url, t, "中国政府网·政策", "政策文件"))
    return out


def index_people_politics():
    """人民网时政频道 8 页。"""
    out, seen = [], set()
    for i in range(1, 8):
        u = "http://politics.people.com.cn/GB/1024/index.html" if i == 1 else \
            f"http://politics.people.com.cn/GB/1024/index{i}.html"
        page = fetch(u)
        if not page:
            continue
        items = re.findall(r'<a[^>]+href=["\']([^"\']*?/n1/20\d{2}/\d{4}/[^"\']+\.html)["\'][^>]*>(.*?)</a>', page, re.S)
        for url, title in items:
            if url.startswith("/"):
                url = "http://politics.people.com.cn" + url
            t = strip_tags(title)
            if t and len(t) >= 6 and url not in seen:
                seen.add(url)
                out.append((url, t, "人民网·时政", "时政"))
    return out


def index_xinhua_politics():
    """新华网时政。"""
    page = fetch("https://www.news.cn/politics/")
    if not page:
        return []
    urls = re.findall(r'href=["\'](https?://[^"\']*?/20\d{6}/[^"\']+\.htm)["\']', page)
    out, seen = [], set()
    for u in dict.fromkeys(urls):
        if u not in seen:
            seen.add(u)
            out.append((u, "", "新华网", "时政"))
    return out


def extract_pubdate(page, url):
    m = re.search(r'(20\d{2})[-/年](\d{1,2})[-/月](\d{1,2})', page[:6000])
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r'/(20\d{2})(\d{2})(\d{2})/', url)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.search(r'/(20\d{2})(\d{2})/', url)
    return f"{m.group(1)}-{m.group(2)}-01" if m else ""


def fetch_article(url, index_title, source, channel):
    page = fetch(url)
    if not page:
        return None
    content = extract_paragraphs(page)
    title = index_title or extract_title(page)
    pub = extract_pubdate(page, url)
    return make_record(url, title, content, source, channel, pub)


def index_jhsjk():
    """人民网·习近平系列重要讲话数据库：按年份分页，覆盖 2021–2026 历年权威时政。"""
    out, seen = [], set()
    for year in range(MIN_YEAR, MAX_YEAR + 1):
        for page_no in range(1, 5):
            if len([x for x in out if x[4] == year]) >= MAX_JHSJK_PER_YEAR:
                break
            idx_url = f"http://jhsjk.people.cn/result?keywords=&year={year}&page={page_no}"
            body = fetch(idx_url)
            if not body:
                break
            ids = list(dict.fromkeys(re.findall(r'href="article/(\d+)"', body)))
            if not ids:
                break
            for aid in ids:
                url = f"http://jhsjk.people.cn/article/{aid}"
                if url not in seen:
                    seen.add(url)
                    out.append((url, "", "人民网·重要讲话数据库", "时政", year))
    return out


def fetch_jhsjk(url, source, channel, year):
    page = fetch(url)
    if not page:
        return None
    paras = extract_paragraphs(page).splitlines()
    if not paras:
        return None
    title = paras[0].lstrip("※").strip()
    content = "\n".join(paras[1:]) if len(paras) > 1 else "\n".join(paras)
    m = re.search(r'(20\d{2})[-年](\d{1,2})[-月](\d{1,2})', page[:8000])
    pub = f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else f"{year}-01-01"
    return make_record(url, title, content, source, channel, pub)


def reuse_old_records():
    """复用旧项目已抓好的真实新闻/政策（同源公开渠道，含完整原文）。"""
    if not os.path.exists(OLD_RAW):
        return []
    data = json.load(open(OLD_RAW, encoding="utf-8"))
    out = []
    for r in data.get("records", []):
        if r.get("data_type") not in ("新闻", "政策"):
            continue
        src = r.get("source", "")
        if "中公" in src:  # 招考信息不属时政
            continue
        url = r.get("url", "")
        title = r.get("title", "") or r.get("title_raw", "")
        content = r.get("content", "") or r.get("content_raw", "")
        # 优先用清洗后字段，字段缺失时回退原始字段
        rec = make_record(url, title, content, src.replace("·政策", "").replace("·时政", ""),
                          r.get("channel", "时政"), r.get("publish_date", ""))
        if rec:
            out.append(rec)
    return out


def main():
    print("=" * 72)
    print("  采集近 5 年真实时政新闻 / 政策（2021–2026）")
    print("=" * 72)
    records = []
    seen = set()

    def add(rec):
        if rec and rec["stable_id"] not in seen:
            seen.add(rec["stable_id"])
            records.append(rec)

    # 1) 复用旧项目真实数据（已有完整正文，速度快、年份含 2025/2026）
    reused = reuse_old_records()
    for r in reused:
        add(r)
    print(f"[1/4] 复用公开来源真实数据：{len(reused)} 条 -> 累计 {len(records)}")

    # 2) 历年权威时政主力：重要讲话数据库（2021–2026 每年均衡）
    jhsjk = index_jhsjk()
    print(f"[2/5] 重要讲话库历年索引：{len(jhsjk)} 条（2021–2026 逐年覆盖）")
    got_j = 0
    for url, _, source, channel, year in jhsjk:
        if stable_id(url) in seen:
            continue
        rec = fetch_jhsjk(url, source, channel, year)
        if rec:
            add(rec)
            got_j += 1
        if got_j % 30 == 0 and got_j > 0:
            print(f"      历年时政已抓 {got_j} 条…")
    print(f"      历年权威时政入库：{got_j} 条 -> 累计 {len(records)}")

    # 3) 新抓索引（政府网历年政策 + 人民网时政 + 新华网）
    idx = index_gov_xxgk() + index_people_politics() + index_xinhua_politics()
    idx = [(u, t, s, c) for (u, t, s, c) in idx if stable_id(u) not in seen]
    idx.sort(key=lambda x: (0 if url_year(x[0]) and url_year(x[0]) < 2026 else 1, url_year(x[0]) or 9999))
    print(f"[3/5] 其他来源去重后待抓：{len(idx)} 条")

    got = 0
    for url, title, source, channel in idx:
        if got >= MAX_NEW_FETCH:
            break
        rec = fetch_article(url, title, source, channel)
        if rec:
            add(rec)
            got += 1
        if got % 40 == 0 and got > 0:
            print(f"      已新抓 {got} 条…")
    print(f"[4/5] 其他来源新抓成功：{got} 条 -> 累计 {len(records)}")

    os.makedirs(os.path.dirname(RAW_PATH), exist_ok=True)
    years = Counter(int(r["publish_date"][:4]) if r.get("publish_date", "")[:4].isdigit() else None
                    for r in records)
    srcs = Counter(r["source"] for r in records)
    with open(RAW_PATH, "w", encoding="utf-8") as f:
        json.dump({"generated_at": dt.datetime.now().isoformat(timespec="seconds"),
                   "scope": f"{MIN_YEAR}–{MAX_YEAR} 真实时政新闻/政策",
                   "count": len(records), "records": records}, f, ensure_ascii=False)
    print(f"[4/4] 已写入脱敏原表：{RAW_PATH}")
    print("  年份分布：" + "、".join(f"{y}年 {years[y]}条" for y in sorted(years) if y is not None))
    print("  来源分布：" + "、".join(f"{k} {v}条" for k, v in srcs.most_common()))
    print("=" * 72)


if __name__ == "__main__":
    main()
