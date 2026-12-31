# -*- coding: utf-8 -*-
"""
时政探测器 · 一键打开（Python 实时服务版）
==========================================
为什么要有这个文件：
  离线保存版 HTML 双击就能开，但如果你想让页面「真的调用 Python 分类器」，
  得先在 shizheng-detector 文件夹里启动 web_app.py（本地服务，默认 127.0.0.1:8765）。
  这个脚本帮你一步做完：启动 Python 服务 → 浏览器打开 /offline（离线保存版页面，
  页面会自动探测 /py-api/ping 并调 /py-api/analyze 实时计算）。

怎么用：
  - 在 shizheng-detector 文件夹里双击「离线页_连Python打开.bat」
  - 或命令行：python open_offline_with_python.py
  - 关掉本窗口 = 停止 Python 服务。

说明：纯 Python 标准库，无需联网、零第三方依赖。
"""
import os
import sys
import threading
import webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

import web_app  # noqa: E402  （复用同一套服务，不重复实现）


def main():
    import argparse
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true")
    args, _ = ap.parse_known_args()

    from http.server import ThreadingHTTPServer
    port = None
    for p in range(args.port, args.port + 20):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", p), web_app.Handler)
            port = p
            break
        except OSError:
            continue
    if port is None:
        print("端口被占用，请换一个：python open_offline_with_python.py --port 9000")
        return 1

    url = f"http://127.0.0.1:{port}/offline"
    print("=" * 64)
    print("  时政探测器 · 离线保存版（连 Python 实时服务）已启动")
    print(f"  浏览器会自动打开：{url}")
    print("  页面会先探测 /py-api/ping：连上就显示「Python 实时服务」并调 /py-api/analyze；")
    print("  关掉本窗口即停止服务（之后的离线页会自动回退到页面内嵌 NB 模型）。")
    print("=" * 64)
    if not args.no_open:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
