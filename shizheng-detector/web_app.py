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
  GET  /api/ping              {"service":"shizheng-detector-python",...} 探测是否连上 Python 服务
  GET  /py-api/analyze?...    同 /api/analyze（离线单文件版「连接动态检测器」模式用，便于和本地同名文件区分）
  GET  /py-api/ping
  GET  /offline                用同一后端服务的「离线保存版」页面（时政探测器，实时调 Python 模型）
  所有响应都带 Access-Control-Allow-Origin: *，允许 file:// 打开的离线页跨源调用本服务（只读、仅本机）。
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
OFFLINE = os.path.join(BASE, "时政检测器·离线保存版.html")
EFF = os.path.join(BASE, "data", "effective_shizheng.csv")
INDEX = os.path.join(BASE, "index.html")
MODEL = D.load_model()
EXAM = TT.load_exam()
# 真实时政索引：标题 -> {url, source, publish_date, content}
PING = {
    "service": "shizheng-detector-python",
    "engine": "web_app.py + detector.py + topic_classifier.py 朴素贝叶斯",
    "model_vocab": MODEL.get("vocab_size", 0),
    "model_train": MODEL.get("train_size", 0),
    "version": "2026-12-31",
}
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
    return D.fusion_distribution(MODEL, title, content)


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
        "ml_vocab": MODEL.get("vocab_size", 0),
        "ml_train": MODEL.get("train_size", 0),
        "ml_accuracy": 0.6337,
        "fusion_weights": {"rule": 0.88, "nb": 0.12},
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
        "source": PING["service"],
        "engine": PING["engine"],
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
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        u = urlparse(self.path)
        path, q = u.path, parse_qs(u.query)
        if path in ("/", "/index.html"):
            try:
                with open(INDEX, encoding="utf-8") as f:
                    return self._send(200, f.read(), "text/html; charset=utf-8")
            except FileNotFoundError:
                return self._send(404, "index.html 缺失", "text/plain; charset=utf-8")
        if path in ("/offline", "/offline.html"):
            # 同一套 Python 实时后端，直接打开「离线保存版」页面（时政探测器）；页面会调用本服务的 /py-api/analyze
            try:
                with open(OFFLINE, encoding="utf-8") as f:
                    return self._send(200, f.read(), "text/html; charset=utf-8")
            except FileNotFoundError:
                return self._send(404, "时政检测器·离线保存版.html 缺失", "text/plain; charset=utf-8")
        if path == "/api/ping" or path == "/py-api/ping":
            return self._send(200, json.dumps(PING, ensure_ascii=False))
        if path in ("/api/analyze", "/py-api/analyze"):
            title = (q.get("title") or [""])[0]
            content = (q.get("content") or [""])[0]
            return self._send(200, json.dumps(do_analyze(title, content), ensure_ascii=False))
        if path in ("/api/samples", "/py-api/samples"):
            picks = [t for t in REAL if "建设" in t or "发展" in t or "改革" in t][:8]
            if len(picks) < 5:
                picks = list(REAL.keys())[:8]
            return self._send(200, json.dumps(
                [{"title": t, "content": REAL[t]["content"][:120],
                  "source": REAL[t]["source"], "publish_date": REAL[t]["publish_date"],
                  "url": REAL[t]["url"]} for t in picks], ensure_ascii=False))
        if path in ("/api/stats", "/py-api/stats"):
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
    print(f"  离线保存版（时政探测器）也连本服务：{url}offline")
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
