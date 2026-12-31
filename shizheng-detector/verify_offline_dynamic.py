# -*- coding: utf-8 -*-
"""
离线页「时政探测器」 × 动态检测器（Python 本地服务） 联动核验
================================================================
确认三件事：
  1. 离线单文件版（时政检测器·离线保存版.html）里真的写了调用 Python 动态检测器的代码
     （/py-api/ping 探测 + /py-api/analyze 实时请求；不是只写着玩）。
  2. 真把 web_app.py 起起来（127.0.0.1:8765）：/py-api/ping 认得出是 Python 服务、
     /py-api/analyze 返回真模型结果、/offline 能打开离线页、响应带 CORS 头（file:// 页面可跨源调）。
  3. 用 jsdom 在「模拟动态检测器（连真 Python）」和「服务没起（回退内嵌模型）」两种情况下
     真点页面上的「开始检测 →」按钮：
       - Python 在线：结果区出现「动态检测器（Python 实时服务）」、与 Python 返回值逐项一致；
       - Python 离线：结果区自动回退「页面内嵌模型」，且结论与应用自身 analyze() 一致。
运行：python verify_offline_dynamic.py
依赖：Node（自带）+ jsdom（Node workspace 里已有）；本机 python 标准库起 web_app。
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, "时政检测器·离线保存版.html")
NODE = r"C:/Users/houti/.workbuddy/binaries/node/versions/22.22.2-2/node.exe"
if not os.path.exists(NODE):
    NODE = "node"
NODE_PATH = r"C:/Users/houti/.workbuddy/binaries/node/workspace/node_modules"

TITLE = "发展新质生产力 推动高质量发展"
CONTENT = "以科技创新引领现代化产业体系建设，人工智能、数字经济等战略性新兴产业加快发展。"


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def check_html():
    html = open(HTML, encoding="utf-8").read()
    must = {
        "调用 ping 探测": "/py-api/ping" in html,
        "调用 analyze": "/py-api/analyze" in html,
        "127.0.0.1 本地回环": "127.0.0.1" in html,
        "fetch 跨源请求": "fetch(" in html,
        "pyProbe 函数": "function pyProbe" in html,
        "pyAnalyze 函数": "function pyAnalyze" in html,
        "结果区来源标注（Python 动态检测器）": "动态检测器（Python 实时服务）" in html,
        "回退提示（页面内嵌模型）": "页面内嵌模型" in html,
        "连接状态条 #pyState": 'id="pyState"' in html,
        "run 改为 async 以等待 Python": "async function run(title, content)" in html,
    }
    ok = True
    for k, v in must.items():
        print(("  [通过] " if v else "  [失败] ") + k)
        ok = ok and v
    return ok, html


def start_server(port):
    out = open(os.path.join(os.environ.get("TEMP", "."), f"_dyn_{port}.log"), "w", encoding="utf-8")
    p = subprocess.Popen([sys.executable, "web_app.py", "--port", str(port)],
                         cwd=BASE, stdout=out, stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            r = urllib.request.urlopen(f"http://127.0.0.1:{port}/py-api/ping", timeout=2)
            if r.status == 200:
                return p
        except Exception:
            time.sleep(0.25)
    p.kill()
    return None


def get(url, timeout=30):
    r = urllib.request.urlopen(url, timeout=timeout)
    return r.status, dict(r.headers), r.read()


def main():
    global_ok = True
    print("一、离线页里确有调用 Python 动态检测器的代码")
    ok, html = check_html()
    global_ok = global_ok and ok

    print("\n二、真起 web_app.py（Python 本地服务）并实测接口（带 CORS）")
    port = free_port()
    srv = start_server(port)
    if srv is None:
        print("  [失败] web_app.py 没起来")
        return 1
    try:
        st, hdr, body = get(f"http://127.0.0.1:{port}/py-api/ping")
        j = json.loads(body)
        ping_ok = (st == 200 and j.get("service") == "shizheng-detector-python"
                   and j.get("model_vocab") == 45837 and j.get("model_train") == 808)
        print(("  [通过] " if ping_ok else "  [失败] ") + f"/py-api/ping → {j}")
        global_ok = global_ok and ping_ok

        q = urllib.parse.urlencode({"title": TITLE, "content": CONTENT})
        st, hdr, body = get(f"http://127.0.0.1:{port}/py-api/analyze?{q}")
        py = json.loads(body)
        an_ok = (st == 200 and py.get("source") == "shizheng-detector-python"
                 and py.get("engine", "").startswith("web_app.py")
                 and len(py.get("distribution", [])) == 11)
        print(("  [通过] " if an_ok else "  [失败] ") +
              f"/py-api/analyze → topic={py.get('topic')} nb={py.get('ml_topic')} conf={py.get('ml_confidence')} "
              f"dist_top={py['distribution'][0]['topic']}/{py['distribution'][0]['p']} source={py.get('source')}")
        global_ok = global_ok and an_ok

        st, hdr, body = get(f"http://127.0.0.1:{port}/offline")
        off_ok = (st == 200 and len(body) > 4_000_000 and b"pyProbe" in body)
        print(("  [通过] " if off_ok else "  [失败] ") + f"/offline → HTTP {st}, {len(body)} 字节")
        global_ok = global_ok and off_ok

        cors_ok = (hdr.get("Access-Control-Allow-Origin") == "*")
        st2, hdr2, _ = get(f"http://127.0.0.1:{port}/py-api/ping")
        cors2 = hdr2.get("Access-Control-Allow-Origin") == "*"
        print(("  [通过] " if (cors_ok and cors2) else "  [失败] ") + "响应头 Access-Control-Allow-Origin: *（file:// 页面可跨源调用）")
        global_ok = global_ok and cors_ok and cors2

        # 用 jsdom 真开离线页：连真 Python / 断网回退，两种场景都点「开始检测 →」
        script = os.path.join(os.environ.get("TEMP", "."), "_offline_dynamic_check.js")
        outjson = os.path.join(os.environ.get("TEMP", "."), "_offline_dynamic_result.json")
        js = r"""
const fs = require('fs');
const { JSDOM } = require('jsdom');
const htmlPath = process.argv[2], port = process.argv[3], title = process.argv[4], content = process.argv[5], outPath = process.argv[6];
const html = fs.readFileSync(htmlPath, 'utf8');
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function scenario(online){
  const dom = new JSDOM(html, {
    runScripts: 'dangerously', url: 'http://127.0.0.1:59999/index.html', pretendToBeVisual: true,
    beforeParse(w){
      w.fetch = async (u, opt) => {
        if (!online) throw new TypeError('Failed to fetch');
        const m = String(u).match(/127\.0\.0\.1:(\d+)(\/.*)$/);
        if (!m) throw new TypeError('Failed to fetch');
        const real = 'http://127.0.0.1:' + port + m[2];
        const r = await fetch(real);
        return r;
      };
    }
  });
  const w = dom.window, d = w.document;
  for (let i = 0; i < 60; i++) { await sleep(100); if (w.PY_STATE !== 'probing' && w.PY_STATE !== 'unknown') break; }
  d.getElementById('title').value = title;
  d.getElementById('content').value = content;
  d.getElementById('go').click();
  for (let i = 0; i < 80; i++) { await sleep(100); if ((d.getElementById('result').innerHTML || '').includes('主题置信度分布')) break; }
  const out = {
    state: (d.getElementById('pyState').textContent || '').replace(/\s+/g, ' ').trim().slice(0, 24),
    stateText: d.getElementById('pyState').textContent,
    result: d.getElementById('result').innerHTML,
    history: [],
  };
  dom.window.close();
  return out;
}

(async () => {
  const on = await scenario(true);
  const off = await scenario(false);
  const slim = o => ({
    state: o.state,
    stateText: o.stateText,
    hasPy: o.result.includes('Python 实时服务'),
    hasEmbed: o.result.includes('页面内嵌模型'),
    hasSrcPy: o.result.includes('来源：Python 动态检测器（实时）'),
    hasSrcEmbed: o.result.includes('来源：页面内嵌（离线兜底）'),
    topTopic: (o.result.match(/<div class="t">([^<]+)/) || [])[1],
    pcts: o.result.match(/<div class="pct">[\d.]+<\/div>/g) || [],
    htmlLen: o.result.length,
  });
  fs.writeFileSync(outPath, JSON.stringify({on: slim(on), off: slim(off)}), 'utf8');
  console.log('__RESULT__' + JSON.stringify({on: slim(on), off: slim(off)}));
})().catch(e => { console.error(e); process.exit(1); });
"""
        with open(script, "w", encoding="utf-8") as f:
            f.write(js)
        env = dict(os.environ, NODE_PATH=NODE_PATH)
        try:
            os.remove(outjson)
        except OSError:
            pass
        p = subprocess.run([NODE, script, HTML, str(port), TITLE, CONTENT, outjson],
                           capture_output=True, text=True, timeout=180, env=env)
        if p.returncode != 0:
            print("  [失败] jsdom 运行出错：", p.stderr[-800:])
            return 1
        if os.path.exists(outjson):
            res = json.load(open(outjson, encoding="utf-8"))
        else:
            lines = [ln for ln in p.stdout.splitlines() if ln.startswith("__RESULT__")]
            if not lines:
                print("  [失败] jsdom 没有输出结果；stdout尾：", p.stdout[-500:], "stderr尾：", p.stderr[-500:])
                return 1
            res = json.loads(lines[-1][len("__RESULT__"):])
        on, off = res["on"], res["off"]

        on_ok = ("已连接" in on["stateText"]) and on["hasPy"] and on["hasSrcPy"] and not on["hasEmbed"] \
            and on["topTopic"] == py["topic"] and len(on["pcts"]) == 11
        print(("  [通过] " if on_ok else "  [失败] ") +
              f"jsdom · Python 在线：状态条「{on['stateText'].strip()[:28]}」 | 结果区标注={'Python 实时服务' if on['hasPy'] else '缺'} | "
              f"页面主题={on['topTopic']} vs Python={py['topic']} | 分布条数={len(on['pcts'])}")

        off_ok = ("未检测到" in off["stateText"]) and ("重试连接" in off["stateText"]) \
            and off["hasEmbed"] and off["hasSrcEmbed"] and not off["hasPy"] \
            and off["topTopic"] == py["topic"] and len(off["pcts"]) == 11
        print(("  [通过] " if off_ok else "  [失败] ") +
              f"jsdom · Python 离线：状态条「{off['stateText'].strip()[:28]}」 | 回退标注={'页面内嵌模型' if off['hasEmbed'] else '缺'} | "
              f"页面主题={off['topTopic']} vs Python={py['topic']} | 分布条数={len(off['pcts'])}")

        d_on = [float(x.split('>')[1].split('<')[0]) for x in on["pcts"]]
        d_off = [float(x.split('>')[1].split('<')[0]) for x in off["pcts"]]
        same = len(d_on) == 11 and len(d_off) == 11 and all(abs(a - b) <= 0.011 for a, b in zip(d_on, d_off))
        print(("  [通过] " if same else "  [失败] ") +
              f"在线（Python）与离线（内嵌）的 11 项分布一致（Python 4 位小数 vs 页面 2 位显示，容差 0.011）："
              f" top={max(d_on)}（在线）/ {max(d_off)}（离线），逐项最大差={max(abs(a - b) for a, b in zip(d_on, d_off)):.4f}")
        global_ok = global_ok and on_ok and off_ok and same
    finally:
        try:
            srv.kill()
        except Exception:
            pass

    print("\n" + "=" * 64)
    print("  离线「时政探测器」× 动态检测器（Python 服务） 联动核验：" + ("全部通过 ✓" if global_ok else "存在失败 ✗"))
    return 0 if global_ok else 1


if __name__ == "__main__":
    sys.exit(main())
