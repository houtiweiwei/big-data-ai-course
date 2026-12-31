# -*- coding: utf-8 -*-
"""
生成「未来考题方向预测」页面 + 为离线版提供可注入的预测区块
==========================================================
深色星空风格，与 index.html 一致；数据来自 results/forecast.json。
"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(BASE, "index.html")
FORECAST = os.path.join(BASE, "results", "forecast.json")
OUT = os.path.join(BASE, "未来考题方向预测.html")

STYLE = re.search(r"<style>([\s\S]*?)</style>", open(INDEX, encoding="utf-8").read()).group(1)

EXTRA_CSS = """
  .fcard{border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:10px 0;background:rgba(10,14,24,.55)}
  .fcard.top{border-color:var(--cyan);background:rgba(45,212,191,.05)}
  .fhead{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px}
  .frank{font-size:12px;color:var(--dim);font-family:Consolas,monospace}
  .fname{font-size:16px;font-weight:700;color:var(--ink)}
  .fscore{font-size:13px;font-family:Consolas,monospace;color:var(--cyan)}
  .fmeta{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
  .lv{font-size:11px;padding:3px 9px;border-radius:5px;font-weight:700}
  .lv.hot{background:rgba(251,113,133,.16);color:var(--red);border:1px solid rgba(251,113,133,.4)}
  .lv.key{background:rgba(251,191,36,.14);color:var(--amber);border:1px solid rgba(251,191,36,.4)}
  .lv.stable{background:rgba(56,189,248,.12);color:var(--blue);border:1px solid rgba(56,189,248,.35)}
  .lv.reserve{background:rgba(148,163,184,.1);color:var(--muted);border:1px solid var(--line)}
  .tr{font-size:11px;padding:3px 9px;border-radius:5px;border:1px solid var(--line);color:var(--muted)}
  .tr.up{color:var(--green);border-color:rgba(52,211,153,.4)}
  .tr.down{color:var(--red);border-color:rgba(251,113,133,.4)}
  .fbasis{font-size:12px;color:var(--muted);margin:6px 0;line-height:1.7}
  .fexams{font-size:12px;color:var(--amber);margin:4px 0}
  .fuse{font-size:12px;color:var(--muted);border-top:1px dashed var(--line);padding-top:8px;margin-top:8px}
  .fuse b{color:var(--cyan)}
  .hero-box{border:1px solid var(--amber);border-radius:12px;padding:16px 20px;background:rgba(251,191,36,.06);margin-bottom:18px}
  .hero-box .t{font-size:16px;font-weight:700;color:var(--amber)}
  .hero-box .top3{font-size:14px;color:var(--ink);margin:8px 0}
  .hero-box .top3 b{color:var(--cyan)}
  .disc{font-size:12px;color:var(--dim);border-top:1px solid var(--line);padding-top:12px;margin-top:20px;line-height:1.8}
"""


def js_level(level):
    return {"高热必背": "hot", "重点跟进": "key", "稳定常考": "stable", "关注储备": "reserve"}.get(level, "reserve")


def make_html(data, standalone=True):
    data_js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    fy = data["forecast_year"]
    title = f"未来考题方向预测 · {fy} 备考" if standalone else "未来方向"
    body = f"""
<canvas id="stars"></canvas>
<div class="app">
  <div class="top">
    <div class="brand"><b>未来考题</b> <span class="arrow">↔</span> 方向预测　<span style="font-size:13px;color:var(--muted);font-weight:400">面向 {fy} 备考</span></div>
    <div class="badges">
      <span class="badge"><i></i>非押题 · 依据可核验</span>
      <span class="badge">{data['shenlun_total']} 条公开真题 · {data['shizheng_total']} 条真实时政</span>
    </div>
  </div>
  <div class="hero-box">
    <div class="t">★ 依据真题频次 + 近 3 年趋势 + 政策密度，最值得投入的前 3 个方向</div>
    <div class="top3">① <b>__TOP1__</b>　② <b>__TOP2__</b>　③ <b>__TOP3__</b></div>
    <div style="font-size:12px;color:var(--muted)">更新于 __GEN__　·　真题跨度 {data['exam_year_span']}　·　热度分满值 100，仅用于排序</div>
  </div>
  <div class="card">
    <h2>10 类考公主题 · 备考优先级排行（点「去检测」可试对应时政）</h2>
    <div id="flist"></div>
    <div class="disc">__DISC__</div>
  </div>
</div>
<script>
const F = {data_js};
const LV = {{'高热必背':'hot','重点跟进':'key','稳定常考':'stable','关注储备':'reserve'}};
const TR = {{'上升':'up','回落':'down','持平':''}};
const AR = {{'上升':'↑ 上升','回落':'↓ 回落','持平':'→ 持平'}};
function esc(s){{return String(s||'').replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]))}}
function renderF(){{
  const box = document.getElementById('flist');
  let h='';
  F.items.forEach(it=>{{
    h += `<div class="fcard ${{it.rank<=3?'top':''}}">
      <div class="fhead"><div><span class="frank">#${{it.rank}}</span>　<span class="fname">${{esc(it.name)}}</span></div>
        <span class="fscore">热度 ${{it.score}}</span></div>
      <div class="fmeta">
        <span class="lv ${{LV[it.level]||'reserve'}}">${{esc(it.level)}}</span>
        <span class="tr ${{TR[it.trend]||''}}">${{AR[it.trend]||''}}</span>
        <span class="tr">申论 ${{it.shenlun_count}} 次</span>
        <span class="tr">近3年 ${{it.recent_count}} 次</span>
        <span class="tr">时政 ${{it.news_total}} 条</span>
      </div>
      <div class="fbasis">依据：${{esc(it.basis.join('；'))}}</div>
      ${{it.top_exams.length?`<div class="fexams">代表真题：${{esc(it.top_exams.join('、'))}}</div>`:''}}
      <div class="fuse"><b>怎么掌握：</b>${{esc(it.mastery)}}<br><b>申论用法：</b>${{esc(it.shenlun_use)}}<br><b>培养能力：</b>${{esc(it.ability)}}</div>
    </div>`;
  }});
  box.innerHTML=h;
}}
(function initStars(){{
  const cv=document.getElementById('stars'),ctx=cv.getContext&&cv.getContext('2d');
  if(!ctx)return;
  let stars=[];
  function resize(){{cv.width=innerWidth;cv.height=innerHeight;stars=Array.from({{length:140}},()=>({{x:Math.random()*cv.width,y:Math.random()*cv.height,r:Math.random()*1.4+.3,a:Math.random(),s:Math.random()*.02+.005}}))}}
  resize();addEventListener('resize',resize);
  (function loop(){{ctx.clearRect(0,0,cv.width,cv.height);
    stars.forEach(st=>{{st.a+=st.s;if(st.a>1||st.a<0)st.s=-st.s;
      ctx.fillStyle=`rgba(220,235,255,${{Math.max(.1,st.a)}})`;ctx.beginPath();ctx.arc(st.x,st.y,st.r,0,7);ctx.fill()}});
    requestAnimationFrame(loop)}})();
}})();
renderF();
</script>
"""
    t = data["top3"]
    body = (body.replace("__TOP1__", t[0]).replace("__TOP2__", t[1]).replace("__TOP3__", t[2])
                .replace("__GEN__", data["generated_at"][:10]).replace("__DISC__", data["disclaimer"]))
    if standalone:
        return f"<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"UTF-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\"><title>{title}</title><style>{STYLE}{EXTRA_CSS}</style></head><body>{body}</body></html>"
    return body


def main():
    data = json.load(open(FORECAST, encoding="utf-8"))
    html = make_html(data, standalone=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print("生成:", OUT, "| 字节:", os.path.getsize(OUT), "| 主题数:", len(data["items"]))
    return html


if __name__ == "__main__":
    main()
