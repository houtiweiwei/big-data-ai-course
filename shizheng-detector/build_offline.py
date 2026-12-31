# -*- coding: utf-8 -*-
"""
生成「单文件离线保存版」HTML
===========================
把 index.html 的深色星空界面 + topic_taxonomy 主题规则 + exam_topics 真题库
+ 993 条真实时政样本，全部内嵌进一个独立 HTML：
双击即开、不依赖本地服务、不依赖 Python、可永久保存/发给老师/拷U盘。
页面同样在浏览器里真跑朴素贝叶斯（内嵌 topic_model.json，11×45837 对数概率）；
判定口径 = 与动态服务版完全一致的「规则 0.88 + 朴素贝叶斯 0.12」融合。
"""
import csv
import json
import math
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(BASE, "index.html")
EXAM_PATH = os.path.join(BASE, "exam_topics.json")
EFF = os.path.join(BASE, "data", "effective_shizheng.csv")
OUT = os.path.join(BASE, "时政检测器·离线保存版.html")

import topic_taxonomy as TT

exam = json.load(open(EXAM_PATH, encoding="utf-8"))
topics = TT.TOPICS
rows = list(csv.DictReader(open(EFF, encoding="utf-8-sig")))
real = [
    {
        "title": r["title"],
        "content": r.get("content", "")[:600],
        "source": r.get("source", ""),
        "publish_date": r.get("publish_date", "")[:10],
        "url": r.get("url", ""),
        "stable_id": r.get("stable_id", ""),
    }
    for r in rows
]

FORECAST_PATH = os.path.join(BASE, "results", "forecast.json")
forecast = json.load(open(FORECAST_PATH, encoding="utf-8")) if os.path.exists(FORECAST_PATH) else None

MODEL_PATH = os.path.join(BASE, "results", "topic_model.json")
MODEL = json.load(open(MODEL_PATH, encoding="utf-8"))
SHARED_LOG = {c: round(MODEL["log_prob"][c][k], 6) for c in MODEL["categories"] for k in list(MODEL["log_prob"][c])[:0]}


def _term_list(model, c):
    """v==默认值 的项不存（JS 端用 default_log 兜底），其余取 6 位小数：省 ~80% 体积。"""
    lp, dflt = model["log_prob"][c], model["default_log"][c]
    return [[k, round(v, 6)] for k, v in lp.items() if v != dflt]


MODEL_EMBED = {
    "v": model_v if (model_v := MODEL["vocab_size"]) else MODEL["vocab_size"],
    "n": MODEL["train_size"],
    "c": MODEL["categories"],
    "p": [round(MODEL["log_prior"][c], 6) for c in MODEL["categories"]],
    "d": [round(MODEL["default_log"][c], 6) for c in MODEL["categories"]],
    "t": [_term_list(MODEL, c) for c in MODEL["categories"]],
}

DATA = {
    "topics": topics,
    "exam": exam,
    "real": real,
    "forecast": forecast,
    "model": MODEL_EMBED,
}
data_js = json.dumps(DATA, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

EXTRA_CSS = """
  .mlinfo{font-size:11px;color:var(--dim);margin:-2px 0 8px 0}
  .mlinfo.srcpy{color:#34d399;font-weight:700}
  .mlinfo.fallback{color:var(--amber);font-weight:700}
  .srcrow{font-size:12px;color:var(--muted);margin:8px 0 2px 0}
  .srcrow b{color:var(--cyan)}
  .srcrow-btn{font-size:12px;margin:0}
  .goPY{font-size:12px;color:var(--cyan);border:1px solid var(--cyan);border-radius:6px;padding:2px 9px;cursor:pointer;background:transparent;margin-left:6px;font-family:inherit}
  .fcard{border:1px solid var(--line);border-radius:10px;padding:13px 15px;margin:9px 0;background:rgba(10,14,24,.55)}
  .fcard.top{border-color:var(--cyan);background:rgba(45,212,191,.05)}
  .fhead{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px}
  .frank{font-size:12px;color:var(--dim);font-family:Consolas,monospace}
  .fname{font-size:15px;font-weight:700;color:var(--ink)}
  .fscore{font-size:13px;font-family:Consolas,monospace;color:var(--cyan)}
  .fmeta{display:flex;gap:8px;flex-wrap:wrap;margin:7px 0}
  .lv{font-size:11px;padding:3px 9px;border-radius:5px;font-weight:700}
  .lv.hot{background:rgba(251,113,133,.16);color:var(--red);border:1px solid rgba(251,113,133,.4)}
  .lv.key{background:rgba(251,191,36,.14);color:var(--amber);border:1px solid rgba(251,191,36,.4)}
  .lv.stable{background:rgba(56,189,248,.12);color:var(--blue);border:1px solid rgba(56,189,248,.35)}
  .lv.reserve{background:rgba(148,163,184,.1);color:var(--muted);border:1px solid var(--line)}
  .tr{font-size:11px;padding:3px 9px;border-radius:5px;border:1px solid var(--line);color:var(--muted)}
  .tr.up{color:var(--green);border-color:rgba(52,211,153,.4)}
  .tr.down{color:var(--red);border-color:rgba(251,113,133,.4)}
  .fbasis{font-size:12px;color:var(--muted);margin:5px 0;line-height:1.7}
  .fexams{font-size:12px;color:var(--amber);margin:4px 0}
  .fuse{font-size:12px;color:var(--muted);border-top:1px dashed var(--line);padding-top:7px;margin-top:7px}
  .fuse b{color:var(--cyan)}
  .hero-box{border:1px solid var(--amber);border-radius:12px;padding:14px 18px;background:rgba(251,191,36,.06);margin-bottom:14px}
  .hero-box .t{font-size:15px;font-weight:700;color:var(--amber)}
  .hero-box .top3{font-size:14px;color:var(--ink);margin:6px 0}
  .hero-box .top3 b{color:var(--cyan)}
  .disc{font-size:12px;color:var(--dim);border-top:1px solid var(--line);padding-top:10px;margin-top:14px;line-height:1.8}
"""

HTML_JS = r"""
const $ = id => document.getElementById(id);
const COLORS = ['#2dd4bf','#34d399','#fbbf24','#f472b6','#a78bfa','#38bdf8','#fb7185','#4ade80','#facc15','#60a5fa'];
const history = [];
const D = __DATA__;
const TOPICS = D.topics;
const EXAM = D.exam;
const REAL = D.real;
let MODEL = D.model || null;                 // 朴素贝叶斯（与 results/topic_model.json 同源）
const CATS = (MODEL && MODEL.c) || TOPICS.map(t => t.name);
const ML = {
  vocab: (MODEL && MODEL.v) || 0,
  train: (MODEL && MODEL.n) || 0,
  accuracy: 0.6337,
  wRule: 0.88, wNB: 0.12,
};
function tokenize(title, content){
  const text = ((title||'') + '「」' + (content||'').slice(0,1200)).replace(/\s+/g,'').replace(/[a-zA-Z0-9]/g,'');
  const a0 = Array.from(text);
  const out = a0.slice();
  for(let i=0;i<a0.length-1;i++) out.push(a0[i]+a0[i+1]);
  return out;
}
/* 真·朴素贝叶斯：与 topic_classifier.predict 同公式（log_prior + Σ log_prob，未见字符用 default_log） */
function nbPredict(title, content){
  if(!MODEL) return {topic:'—', conf:0, scores:{}};
  const toks = tokenize(title, content);
  const cats = MODEL.c;
  const idx = {}; cats.forEach((c,i)=>idx[c]=i);
  const maps = {}; cats.forEach((c,i)=>{ const m={}; (MODEL.t[i]||[]).forEach(([t,v])=>{ m[t]=v; }); maps[c]=m; });
  const scores = {};
  for(let i=0;i<cats.length;i++){
    const c = cats[i];
    let s = MODEL.p[i];
    const lp = maps[c], dflt = MODEL.d[i];
    for(const t of toks){ s += (lp[t] !== undefined ? lp[t] : dflt); }
    scores[c] = s;
  }
  const ordered = cats.map(c=>({c, s:scores[c]})).sort((a,b)=>b.s-a.s);
  const gap = ordered.length>1 ? ordered[0].s-ordered[1].s : 1.0;
  const conf = 1/(1+Math.exp(-Math.min(Math.max(gap/5.0,-10),10)));
  return {topic:ordered[0].c, conf:Math.round(conf*10000)/10000, scores, gap:Math.round(gap*1000)/1000};
}
/* 与 detector.fusion_distribution 完全同一口径：规则 0.88 + NB 0.12 融合分布 */
function fusionDistribution(title, content, nb){
  const text = (title||'') + ' ' + (content||'');
  const rule = {};
  for(const t of TOPICS){
    const kws = t.keywords || [];
    rule[t.name] = kws.length ? kws.reduce((a,k)=>a + (text.includes(k) ? ((title||'').includes(k) ? 3 : 1) : 0), 0) : 0;
  }
  const rmax = Math.max(...Object.values(rule)) || 1;
  const denom = Math.max(1, rmax/5);
  const zr = {};
  for(const k in rule) zr[k] = (rule[k]-rmax)/denom;
  const sv = Object.values(nb.scores || {}).sort((a,b)=>b-a);
  const top = sv[0] ?? 0, second = sv.length>1 ? sv[1] : top-10;
  const bt = Math.max(2.0, (top-second)/2.2);
  const zb = {};
  for(const k in nb.scores) zb[k] = (nb.scores[k]-top)/bt;
  const logits = {};
  for(const k in rule) logits[k] = 0.88*zr[k] + 0.12*((zb[k] !== undefined) ? zb[k] : -1e3);
  const m = Math.max(...Object.values(logits));
  const exps = Object.keys(logits).map(k=>({topic:k, e:Math.exp(logits[k]-m)}));
  const tot = exps.reduce((a,b)=>a+b.e,0) || 1;
  return exps.map(x=>({topic:x.topic, p:Math.round(x.e/tot*10000)/10000})).sort((a,b)=>b.p-a.p);
}
const REAL_BY_TITLE = {};
REAL.forEach(r => { REAL_BY_TITLE[r.title] = r; });
const KEYWORDS = {};
TOPICS.forEach(t => { KEYWORDS[t.name] = t.keywords || []; });

function esc(s){return String(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}

function topicByName(name){ for(const t of TOPICS){ if(t.name===name) return t; } return null; }
function sourceName(sid){ for(const s of EXAM.sources){ if(s.id===sid) return s.name; } return sid; }

function shared(core, other){
  const out=[];
  for(const k of core){
    if(other.includes(k)) out.push(k);
    else if(other.some(o=>o.length>=2 && k.length>=2 && (o.includes(k)||k.includes(o)))) out.push(k);
  }
  return [...new Set(out)];
}

function ruleLabel(title, content){
  const text = (title||'') + ' ' + (content||'').slice(0,1500);
  let best='', bestScore=0;
  for(const t of TOPICS){
    const kws = t.keywords || [];
    if(!kws.length) continue;
    let s=0;
    for(const k of kws){ if(text.includes(k)) s += (title||'').includes(k) ? 3 : 1; }
    if(s>bestScore){ bestScore=s; best=t.name; }
  }
  return bestScore===0 ? '综合时政与其他' : best;
}

function matchExam(topicName){
  const t = topicByName(topicName);
  const core = t ? (t.keywords||[]) : [];
  if(!core.length) return [[],[]];
  const shenlun=[], changshi=[];
  for(const th of EXAM.shenlun_themes){
    const sh = shared(core, th.keywords||[]);
    if(sh.length>=2) shenlun.push({year:th.year,exam:th.exam,paper:th.paper,theme:th.theme,
      field:th.field,stance:th.stance,source:th.source,matched:sh});
  }
  for(const cp of EXAM.changshi_points){
    const sh = shared(core, cp.keywords||[]);
    if(sh.length>=2) changshi.push({topic:cp.topic,years:cp.years,note:cp.note,source:cp.source,matched:sh});
  }
  return [shenlun, changshi];
}

function distribution(title, content){
  const text = (title||'') + ' ' + (content||'');
  let rmax=0; const rule={};
  for(const t of TOPICS){
    const kws=t.keywords||[];
    let s=0;
    if(kws.length){ for(const k of kws){ if(text.includes(k)) s += (title||'').includes(k)?3:1; } }
    rule[t.name]=s; if(s>rmax) rmax=s;
  }
  const denom = Math.max(1, rmax/5);
  let maxZ=-1e9; const z={};
  for(const t of TOPICS){ const v=(rule[t.name]-rmax)/denom; z[t.name]=v; if(v>maxZ) maxZ=v; }
  const exps = TOPICS.map(t=>({topic:t.name, e:Math.exp(z[t.name]-maxZ)}));
  const tot = exps.reduce((a,b)=>a+b.e,0) || 1;
  return exps.map(x=>({topic:x.topic, p:Math.round(x.e/tot*10000)/10000}))
             .sort((a,b)=>b.p-a.p);
}

function findReal(title){
  if(REAL_BY_TITLE[title]) return REAL_BY_TITLE[title];
  for(const r of REAL){ if(r.title.length>=10 && (r.title.includes(title)||title.includes(r.title))) return r; }
  return null;
}


/* ===== 与动态检测器（Python 本地服务 web_app.py）结合 ===== */
/* Python 服务默认端口 8765；若被占用，web_app.py 会顺延到 8766..8784，所以逐个探 */
const PY_PORTS = Array.from({length: 20}, (_, i) => 8765 + i);
let PY_PORT = null;              // 已连上的 Python 服务端口
let PY_STATE = 'unknown';        // unknown | probing | connected | offline
const PY_QUERY = new URLSearchParams((typeof location !== 'undefined' && location.search) || '');
if (PY_QUERY.get('pyport')) PY_PORTS.unshift(parseInt(PY_QUERY.get('pyport'), 10));

function pyUrl(path, port){
  return 'http://127.0.0.1:' + (port || PY_PORT || 8765) + path;
}
async function pyFetch(path, ms){
  const ctl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
  const timer = ctl ? setTimeout(() => ctl.abort(), ms || 2500) : null;
  try{
    const r = await fetch(pyUrl(path), {signal: ctl ? ctl.signal : undefined});
    if(!r.ok) throw new Error('HTTP ' + r.status);
    return await r.json();
  } finally { if(timer) clearTimeout(timer); }
}
/* 探测动态检测器是否已启动（遍历 8765..8784） */
async function pyProbe(){
  PY_STATE = 'probing';
  for(const port of PY_PORTS){
    try{
      const j = await pyFetch('/py-api/ping', 900);
      if(j && j.service === 'shizheng-detector-python'){
        PY_PORT = port; PY_STATE = 'connected';
        const st = $('pyState');
        if(st) st.innerHTML = '🐍 已连接 <b>动态检测器（Python 实时服务）</b> · 127.0.0.1:' + port + ' · ' + esc(j.engine || '');
        return j;
      }
    }catch(e){ /* 该端口没有 Python 服务，继续下一个 */ }
  }
  PY_PORT = null; PY_STATE = 'offline';
  const st = $('pyState');
  if(st){
    st.innerHTML = '⚪ 未检测到 <b>动态检测器（Python 本地服务）</b> · 当前用<b>页面内嵌模型</b>计算（与 Python 同一套 0.88/0.12 口径）'
      + '<span class="srcrow-btn" style="display:inline-block"><button class="goPY" style="font-size:12px;color:#2dd4bf;border:1px solid #2dd4bf;border-radius:6px;padding:2px 9px;cursor:pointer;background:transparent;margin-left:6px;font-family:inherit" onclick="pyProbe()">重试连接</button></span>'
      + '<div style="font-size:11px;color:#5a6a86;margin-top:4px">想现场调用 Python：在 shizheng-detector 文件夹里双击 <b>动态检测器.bat</b>（启动 Python 本地服务），再回到本页点「重试连接」即可；不连也能用（同一套 0.88/0.12 口径）。</div>';
  }
  return null;
}
/* 调用 Python 动态检测器做一次完整检测；连不上返回 null（调用方回退内嵌模型） */
async function pyAnalyze(title, content){
  if(PY_STATE !== 'connected'){
    const p = await pyProbe();
    if(!p) return null;
  }
  try{
    const q = 'title=' + encodeURIComponent(title) + '&content=' + encodeURIComponent(content || '');
    const res = await pyFetch('/py-api/analyze?' + q, 8000);
    if(res && res.error) return {error: res.error};
    res.source_kind = 'python';
    return res;
  }catch(e){
    PY_STATE = 'offline'; PY_PORT = null;
    const st = $('pyState');
    if(st) st.innerHTML = '⚪ 动态检测器连接中断，已回退 <b>页面内嵌模型</b>';
    return null;
  }
}

function analyze(title, content){
  title=(title||'').trim(); content=(content||'').trim();
  if(!title) return {error:'请输入时政标题'};
  const topic = ruleLabel(title, content);
  const t = topicByName(topic);
  let [shenlun_hits, changshi_hits] = matchExam(topic);
  const seen = {}; const uniq=[];
  for(const h of shenlun_hits){
    const key=[h.year,h.exam,h.paper,h.theme].join('|');
    if(!seen[key]){ seen[key]=1; uniq.push(h); }
  }
  shenlun_hits = uniq.sort((a,b)=>b.year-a.year || a.exam.localeCompare(b.exam));
  const in_exam = !!(shenlun_hits.length || changshi_hits.length);
  const in_shenlun = shenlun_hits.length>0;
  let relation_level;
  if(in_shenlun && changshi_hits.length) relation_level='双命中（申论 + 常识）';
  else if(in_shenlun) relation_level='申论主题命中';
  else if(changshi_hits.length) relation_level='常识考点命中';
  else relation_level='暂未直接命中（可作储备素材）';
  const nb = nbPredict(title, content);
  const dist = fusionDistribution(title, content, nb);
  return {
    title, topic, ml_topic:nb.topic, ml_confidence:nb.conf, agree:(nb.topic===topic), in_exam, in_shenlun, relation_level,
    relation:t.relation, mastery:t.mastery, shenlun_use:t.shenlun_use, ability:t.ability,
    distribution:dist,
    shenlun_hits:shenlun_hits.slice(0,8).map(h=>({...h,source_name:sourceName(h.source)})),
    changshi_hits:changshi_hits.map(h=>({...h,source_name:sourceName(h.source)})),
    real:findReal(title),
  };
}

function render(res){
  const top = res.distribution[0];
  let html = '';
  html += `<div class="topic-hero"><div><div class="t">${esc(res.topic)}</div>
    <div class="sub">规则 0.88 + 朴素贝叶斯 0.12 融合 · 贝叶斯交叉验证：${esc(res.ml_topic)}（${res.agree?'一致 ✓':'有分歧，以规则为准'}）</div></div>
    <div class="flags">
      <span class="flag ${res.in_exam?'yes':'no'}">国考/省考：${res.in_exam?'是 ✓':'否'}</span>
      <span class="flag ${res.in_shenlun?'yes':'no'}">申论：${res.in_shenlun?'是 ✓':'否'}</span>
      <span class="flag rel">${esc(res.relation_level)}</span>
    </div></div>`;

  const isPy = res.source_kind === 'python';
  html += `<div class="srcrow">${isPy
    ? '🐍 本次结果由 <b>动态检测器（Python 实时服务）</b> 现场计算：web_app.py 调用 detector.py + topic_classifier.py 的朴素贝叶斯模型，经 HTTP 传给本页显示'
    : '📄 本次结果由 <b>页面内嵌模型</b> 计算（与 Python 同一套 0.88/0.12 口径）；未连接到动态检测器'}</div>`;
  html += `<div class="sec-title">各主题置信度分布 · 规则 0.88 + 朴素贝叶斯 0.12 融合（${isPy ? 'Python 模型实时计算' : '页面内实时计算'}）</div>`;
  const vocab = isPy ? (res.ml_vocab || ML.vocab) : ML.vocab;
  const train = isPy ? (res.ml_train || ML.train) : ML.train;
  html += `<div class="mlinfo ${isPy ? 'srcpy' : 'fallback'}">本模型：字符 n-gram 朴素贝叶斯 · ${vocab} 特征 · ${train} 条训练样本 · 融合权重 规则 ${ML.wRule} / NB ${ML.wNB} · 来源：${isPy ? 'Python 动态检测器（实时）' : '页面内嵌（离线兜底）'}</div>`;
  res.distribution.forEach((d,i)=>{
    const c = COLORS[i % COLORS.length];
    const w = Math.max(1.5, d.p*100);
    html += `<div class="dist-row ${i===0?'top':''}"><div class="name">${esc(d.topic)}</div>
      <div class="bar"><div class="fill" data-w="${w.toFixed(1)}" style="background:${c}"></div></div>
      <div class="pct">${d.p.toFixed(2)}</div></div>`;
  });

  if(res.changshi_hits && res.changshi_hits.length){
    html += `<div class="sec-title">行测常识 / 政治理论命中</div>`;
    res.changshi_hits.forEach(h=>{
      html += `<div class="hit cs"><div class="h">${esc(h.topic)}</div>
        <div class="m">${esc(h.years)} · ${esc(h.note)}｜来源 ${esc(h.source)} ${esc(h.source_name)}</div></div>`;
    });
  }
  if(res.shenlun_hits && res.shenlun_hits.length){
    html += `<div class="sec-title">申论真题命中（主题级）</div>`;
    res.shenlun_hits.forEach(h=>{
      html += `<div class="hit"><div class="h">${esc(h.year)} ${esc(h.exam)}·${esc(h.paper)}：《${esc(h.theme)}》</div>
        <div class="m">命中词：<span class="kw">${esc((h.matched||[]).join('、'))}</span>｜立意：${esc(h.stance)}｜来源 ${esc(h.source)}</div></div>`;
    });
  }
  if(!res.in_exam){
    html += `<div class="sec-title">真题对照</div><div class="readout"><span class="k">说明</span>该主题暂无已核实的公开真题直接命中，可作时政储备与背景了解。</div>`;
  }

  html += `<div class="sec-title">检测器解读 · 怎么掌握、怎么写进申论</div>`;
  html += `<div class="readout"><span class="k">① 关系</span>${esc(res.relation)}</div>`;
  html += `<div class="readout"><span class="k">② 掌握</span>${esc(res.mastery)}</div>`;
  html += `<div class="readout"><span class="k">③ 申论用法</span>${esc(res.shenlun_use)}</div>`;
  html += `<div class="readout"><span class="k">④ 培养能力</span>${esc(res.ability)}</div>`;
  if(res.real && res.real.url){
    html += `<a class="src-link" href="${esc(res.real.url)}" target="_blank">⑤ 原文出处：${esc(res.real.source)} · ${esc(res.real.publish_date)} ↗</a>`;
  }
  $('result').innerHTML = html;
  requestAnimationFrame(()=>setTimeout(()=>{
    document.querySelectorAll('.fill').forEach(el=>{el.style.width = el.dataset.w+'%'});
  },40));
  document.querySelectorAll('.bub').forEach(b=>b.classList.toggle('on', b.dataset.topic===res.topic));
}

async function run(title, content){
  title = (title ?? $('title').value).trim();
  content = (content ?? $('content').value).trim();
  if(!title){$('title').focus();return}
  $('title').value = title; $('content').value = content;
  $('flow').classList.add('run');
  $('fnIn').classList.add('active');
  try{
    /* 第一优先：调用 Python 写的动态检测器（web_app.py 本地服务，真模型实时推理） */
    let res = await pyAnalyze(title, content);
    let fromPy = true;
    if(!res){
      /* 连不上 Python 服务：回退页面内嵌模型（同一套标准，结果应与 Python 一致） */
      res = analyze(title, content);
      fromPy = false;
    }
    if(res.error){$('result').innerHTML='<div class="empty warn">'+esc(res.error)+'</div>';return}
    $('fnIn').classList.remove('active'); $('fnOut').classList.add('active');
    render(res);
    history.unshift(title);
    renderHist();
  }finally{
    $('flow').classList.remove('run');
    $('fnIn').classList.remove('active'); $('fnOut').classList.remove('active');
  }
}

function renderHist(){
  const seen = [...new Set(history)].slice(0,12);
  $('hist').innerHTML = seen.map(t=>`<span data-t="${esc(t)}">${esc(t.slice(0,32))}</span>`).join('');
  $('hist').querySelectorAll('span').forEach(s=>s.onclick=()=>run(s.dataset.t,''));
}

function renderForecast(){
  const F = D.forecast;
  if(!F || !$('flist')) return;
  const LV={'高热必背':'hot','重点跟进':'key','稳定常考':'stable','关注储备':'reserve'};
  const TR={'上升':'up','回落':'down','持平':''};
  const AR={'上升':'↑ 上升','回落':'↓ 回落','持平':'→ 持平'};
  const t=F.top3;
  $('ftop3').innerHTML=`① <b>${esc(t[0])}</b>　② <b>${esc(t[1])}</b>　③ <b>${esc(t[2])}</b>`;
  $('fmeta').textContent=`更新于 ${esc(F.generated_at.slice(0,10))} · 真题跨度 ${esc(F.exam_year_span)} · 热度分满值 100，仅用于排序`;
  let h='';
  F.items.forEach(it=>{
    h+=`<div class="fcard ${it.rank<=3?'top':''}">
      <div class="fhead"><div><span class="frank">#${it.rank}</span>　<span class="fname">${esc(it.name)}</span></div>
        <span class="fscore">热度 ${it.score}</span></div>
      <div class="fmeta">
        <span class="lv ${LV[it.level]||'reserve'}">${esc(it.level)}</span>
        <span class="tr ${TR[it.trend]||''}">${AR[it.trend]||''}</span>
        <span class="tr">申论 ${it.shenlun_count} 次</span>
        <span class="tr">近3年 ${it.recent_count} 次</span>
        <span class="tr">时政 ${it.news_total} 条</span>
      </div>
      <div class="fbasis">依据：${esc(it.basis.join('；'))}</div>
      ${it.top_exams.length?`<div class="fexams">代表真题：${esc(it.top_exams.join('、'))}</div>`:''}
      <div class="fuse"><b>怎么掌握：</b>${esc(it.mastery)}<br><b>申论用法：</b>${esc(it.shenlun_use)}<br><b>培养能力：</b>${esc(it.ability)}</div>
    </div>`;
  });
  $('flist').innerHTML=h;
  $('fdisc').textContent=F.disclaimer;
}

function init(){
  const cv=$('stars'),ctx=cv.getContext && cv.getContext('2d');
  if(ctx){
    let stars=[];
    function resize(){cv.width=innerWidth;cv.height=innerHeight;stars=Array.from({length:140},()=>({x:Math.random()*cv.width,y:Math.random()*cv.height,r:Math.random()*1.4+.3,a:Math.random(),s:Math.random()*.02+.005}))}
    resize(); addEventListener('resize',resize);
    (function loop(){ctx.clearRect(0,0,cv.width,cv.height);
      stars.forEach(st=>{st.a+=st.s;if(st.a>1||st.a<0)st.s=-st.s;
        ctx.fillStyle=`rgba(220,235,255,${Math.max(.1,st.a)})`;ctx.beginPath();ctx.arc(st.x,st.y,st.r,0,7);ctx.fill()});
      requestAnimationFrame(loop)})();
  }

  $('go').onclick=()=>run();
  $('title').onkeydown=e=>{if(e.key==='Enter')run()};
  $('rand').onclick=()=>{const x=REAL[Math.floor(Math.random()*REAL.length)];run(x.title,x.content)};

  $('bStat').textContent=`${REAL.length} 条真实时政 · ${EXAM.shenlun_themes.length} 条公开真题`;
  pyProbe().catch(()=>{});   // 启动即探测动态检测器（Python 服务），连上后每次检测直接调 Python

  const picks = REAL.filter(r=>/建设|发展|改革/.test(r.title)).slice(0,5);
  $('chips').innerHTML = picks.map(x=>`<span class="chip" data-t="${esc(x.title)}">${esc(x.title.slice(0,20))}…</span>`).join('');
  $('chips').querySelectorAll('.chip').forEach(c=>c.onclick=()=>run(c.dataset.t,''));

  const topicSample = {
    '生态文明与绿色发展':'以美丽中国建设全面推进人与自然和谐共生的现代化',
    '新质生产力与高质量发展':'发展新质生产力 推动高质量发展',
    '乡村振兴与城乡融合':'推进乡村全面振兴 建设宜居宜业和美乡村',
    '法治政府与行政执法':'完善法治政府建设 推进严格规范公正文明执法',
    '党的创新理论与重要会议':'深入学习贯彻党的创新理论 凝聚奋进力量',
    '文化自信与守正创新':'推进文化自信自强 建设社会主义文化强国',
    '民生保障与社会治理':'健全社会保障体系 提升基层治理效能',
    '五年规划与重大战略':'落实好五年规划 开创高质量发展新局面',
    '人才强国与青年担当':'加快建设人才强国 激励青年挺膺担当',
    '改革创新与系统观念':'以章法促进长远发展 坚持系统观念',
    '综合时政与其他':'',
  };
  const tnames = TOPICS.slice(0,10).map(t=>t.name);
  $('bubbles').innerHTML = tnames.map((t,i)=>`<div class="bub" data-topic="${esc(t)}" data-s="${esc(topicSample[t]||t)}" style="border-color:${COLORS[i%COLORS.length]}55">${esc(t)}</div>`).join('');
  $('bubbles').querySelectorAll('.bub').forEach(b=>b.onclick=()=>{run(b.dataset.s,'')});
  renderForecast();
}
init();
"""

base = open(INDEX, encoding="utf-8").read()
new_script = "<script>\n" + HTML_JS.replace("__DATA__", data_js) + "\n</script>"
base = re.sub(r"<script>[\s\S]*?</script>", lambda m: new_script, base, count=1)
note_idx = open(INDEX, encoding="utf-8").read().find('id="vocab"')
base = re.sub(r'<div class="note">.*?</div>',
    '<div class="note"><b>离线保存版 = 时政探测器 + 动态检测器结合</b>：每次点「开始检测」会先调用 <b>动态检测器（Python 本地服务 web_app.py）</b>——由 Python 的 detector.py + topic_classifier.py 用已训练的朴素贝叶斯模型（字符 n-gram，' + str(MODEL["vocab_size"]) + ' 特征、' + str(MODEL["train_size"]) + ' 条训练样本）现场算，结果经 HTTP 返回本页显示；'
    '连不上 Python（没开服务 / 断网）时自动回退到<b>页面内嵌的同款模型</b>（同一套 0.88/0.12 融合口径，结果一致），双击即开也能用。'
    '判「进了」=<b>主题级命中</b>（≥2 个共同核心词），附命中词与来源可核对。（结果区会标明本次是 Python 实时算的、还是内嵌模型算的）</div>',
    base, count=1, flags=re.S)
base = base.replace(
    "连接本地服务失败。请通过桌面「动态检测器.bat」打开本界面（不要直接双击 HTML）。",
    "检测出错，请刷新重试。"
)

# 在「检测结果」卡片的 h2 后插入：Python 动态检测器连接状态条（每次检测自动调用；连不上才回退内嵌模型）
base = base.replace(
    '<h2>② 检测结果 · 实时解读</h2>',
    '<h2>② 检测结果 · 实时解读</h2>\n'
    '      <div class="srcrow" id="pyState">⏳ 正在探测 <b>动态检测器（Python 本地服务）</b>…</div>',
    1
)
base = base.replace("动态检测器</span>", "离线保存版</span>")

# 注入预测区块样式
base = base.replace("</style>", EXTRA_CSS + "\n</style>", 1)

# 注入预测区块（放在检测历史卡片之后）
forecast_block = """
  <div class="card" style="margin-top:20px" id="fcard">
    <h2>⑤ 未来考题方向预测 · 备考优先级（非押题，每年自动更新）</h2>
    <div class="hero-box">
      <div class="t">★ 依据真题频次 + 近 3 年趋势 + 政策密度，最值得投入的前 3 个方向</div>
      <div class="top3" id="ftop3"></div>
      <div style="font-size:12px;color:var(--muted)" id="fmeta"></div>
    </div>
    <div id="flist"></div>
    <div class="disc" id="fdisc"></div>
  </div>
"""
base = base.replace("    <div class=\"hist\" id=\"hist\"><span style=\"border:none;color:var(--dim)\">还没有检测记录</span></div>\n  </div>\n</div>",
                    "    <div class=\"hist\" id=\"hist\"><span style=\"border:none;color:var(--dim)\">还没有检测记录</span></div>\n  </div>\n" + forecast_block + "\n</div>", 1)
open(OUT, "w", encoding="utf-8").write(base)
print("生成:", OUT, "| 字节:", os.path.getsize(OUT), "| 真实时政:", len(real), "| 真题:", len(exam["shenlun_themes"]))
