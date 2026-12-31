# -*- coding: utf-8 -*-
"""
时政 ↔ 考题 ↔ 申论 检测器 · 动态网页版（本地服务）
==================================================
纯 Python 标准库，零第三方依赖，断网可跑。
双击「动态检测器.bat」→ 启动本地服务 + 自动打开浏览器。

接口：
  GET  /                      动态交互界面 index.html
  GET  /api/analyze?title=&content=  完整检测（主题/置信度分布/真题/解读/原文）
  GET  /api/samples           若干真实时政示例（可一键填入）
  GET  /api/stats             数据集与真值库统计
"""
import argparse
import csv
import json
import math
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

import detector as D
import topic_classifier as TC
import topic_taxonomy as TT

BASE = os.path.dirname(os.path.abspath(__file__))
EFF = os.path.join(BASE, "data", "effective_shizheng.csv")
INDEX = os.path.join(BASE, "index.html")
MODEL = D.load_model()
EXAM = TT.load_exam()
# 真实时政索引：标题 -> {url, source, publish_date, content}
REAL = {}
REAL_COUNT = 0
with open(EFF, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        REAL_COUNT += 1
        REAL[r["title"]] = {
            "url": r.get("url", ""), "source": r.get("source", ""),
            "publish_date": r.get("publish_date", "")[:10],
            "content": r.get("content", ""), "stable_id": r.get("stable_id", ""),
        }


def distribution(title, content):
    """规则（对齐真题，为主）+ 朴素贝叶斯（交叉验证）融合的可视化置信度分布。"""
    text = f"{title} {content or ''}"
    rule = {}
    for name, kws in TC.KEYWORDS.items():
        if not kws:
            rule[name] = 0.0
            continue
        rule[name] = sum(3 if k in (title or "") else 1 for k in kws if k in text)
    rmax = max(rule.values()) or 1.0
    zr = {c: (rule[c] - rmax) / max(1.0, rmax / 5.0) for c in rule}
    _, _, scores = TC.predict(MODEL, title, content or "")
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


def find_real(title, content):
    """若输入命中真实时政库，返回可溯源的原文信息。"""
    if title in REAL:
        return REAL[title]
    for t, info in REAL.items():
        if len(t) >= 10 and (t in title or title in t):
            return info
    return None


def do_analyze(title, content):
    title = (title or "").strip()
    content = (content or "").strip()
    if not title:
        return {"error": "请输入时政标题"}
    res = D.analyze(title, content, MODEL)
    dist = distribution(title, content)
    real = find_real(title, content)
    # 来源名称
    def src_name(sid):
        s = TT.source_by_id(sid, EXAM)
        return s.get("name", sid)
    return {
        "title": title,
        "topic": res["topic"],
        "ml_topic": res["ml_topic"],
        "ml_confidence": res["ml_confidence"],
        "agree": res["agree"],
        "in_exam": res["in_exam"],
        "in_shenlun": res["in_shenlun"],
        "relation_level": res["relation_level"],
        "relation": res["relation"],
        "mastery": res["mastery"],
        "shenlun_use": res["shenlun_use"],
        "ability": res["ability"],
        "distribution": dist,
        "shenlun_hits": [
            {"year": h["year"], "exam": h["exam"], "paper": h["paper"],
             "theme": h["theme"], "stance": h["stance"], "field": h["field"],
             "matched": h["matched"], "source": h["source"],
             "source_name": src_name(h["source"])}
            for h in res["shenlun_hits"][:8]
        ],
        "changshi_hits": [
            {"topic": h["topic"], "years": h["years"], "note": h["note"],
             "source": h["source"], "source_name": src_name(h["source"])}
            for h in res["changshi_hits"]
        ],
        "real": real,
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # 保持控制台干净

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        path, q = u.path, parse_qs(u.query)
        if path in ("/", "/index.html"):
            try:
                with open(INDEX, encoding="utf-8") as f:
                    return self._send(200, f.read(), "text/html; charset=utf-8")
            except FileNotFoundError:
                return self._send(404, "index.html 缺失", "text/plain; charset=utf-8")
        if path == "/api/analyze":
            title = (q.get("title") or [""])[0]
            content = (q.get("content") or [""])[0]
            return self._send(200, json.dumps(do_analyze(title, content), ensure_ascii=False))
        if path == "/api/samples":
            picks = [t for t in REAL if "建设" in t or "发展" in t or "改革" in t][:8]
            if len(picks) < 5:
                picks = list(REAL.keys())[:8]
            return self._send(200, json.dumps(
                [{"title": t, "content": REAL[t]["content"][:120],
                  "source": REAL[t]["source"], "publish_date": REAL[t]["publish_date"],
                  "url": REAL[t]["url"]} for t in picks], ensure_ascii=False))
        if path == "/api/stats":
            return self._send(200, json.dumps({
                "real_count": REAL_COUNT,
                "shenlun_themes": len(EXAM["shenlun_themes"]),
                "changshi_points": len(EXAM["changshi_points"]),
                "sources": len(EXAM["sources"]),
                "topics": [t["name"] for t in TT.TOPICS[:-1]],
                "model_vocab": MODEL["vocab_size"],
                "accuracy": 0.6281,
            }, ensure_ascii=False))
        return self._send(404, json.dumps({"error": "not found"}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--open", action="store_true", help="启动后自动打开浏览器")
    args = ap.parse_args()
    port = args.port
    for p in range(args.port, args.port + 20):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            port = p
            break
        except OSError:
            continue
    else:
        print("端口被占用，请换一个：python web_app.py --port 9000")
        return 1
    url = f"http://127.0.0.1:{port}/"
    print("=" * 64)
    print("  时政 ↔ 考题 ↔ 申论 检测器 · 动态网页版已启动")
    print(f"  地址：{url}")
    print("  使用：在浏览器里输入时政标题即可检测；关闭本窗口即停止服务")
    print("=" * 64)
    if args.open:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
