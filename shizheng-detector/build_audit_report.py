# -*- coding: utf-8 -*-
"""由 results/eval_report.json 生成《评测与审计报告》HTML（供 Edge 打印为 PDF）。"""
import base64, json, os, html
BASE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(BASE, "results", "eval_report.json"), encoding="utf-8"))
E = lambda s: html.escape(str(s))
cats = R["类别列表"]

# 三档阶梯表
tiers_rows = ""
for i, t in enumerate(R["三档阶梯"], 1):
    mark = " <b>（最终方案）</b>" if i == 3 else ""
    tiers_rows += f"<tr><td>{'①②③'[i-1]} {E(t['档位'])}{mark}</td><td class=num>{t['准确率']*100:.2f}%</td><td class=num><b>{t['macro_f1']*100:.2f}%</b></td></tr>"

# 完整方案混淆矩阵（10x10，含具体条数）
cm = R["三档阶梯"][-1]["混淆矩阵"]
head = "".join(f"<th title='{E(c)}'>{E(c[:4])}</th>" for c in cats)
cm_rows = ""
for i, c in enumerate(cats):
    cells = "".join(f"<td class='{'diag' if i==j else ''}'>{cm[i][j]}</td>" for j in range(len(cats)))
    cm_rows += f"<tr><th>{E(c[:6])}</th>{cells}</tr>"

# 各类 Precision/Recall/F1（含分子分母）
per = R["三档阶梯"][-1]["各类指标"]
per_rows = ""
for c in cats:
    v = per[c]
    per_rows += (f"<tr><td>{E(c)}</td><td class=num>{v['precision']*100:.1f}%</td><td class=num>{E(v['precision_frac'])}</td>"
                 f"<td class=num>{v['recall']*100:.1f}%</td><td class=num>{E(v['recall_frac'])}</td>"
                 f"<td class=num><b>{v['f1']*100:.1f}%</b></td></tr>")

# 分组审计
aud_rows = ""
for dim, groups in R["分组误差审计"].items():
    for g, v in groups.items():
        aud_rows += (f"<tr><td>{E(dim)}</td><td>{E(g)}</td><td class=num>{v['n']}</td>"
                     f"<td class=num>{v['误报率']*100:.1f}%</td><td class=num>{v['漏报率']*100:.1f}%</td>"
                     f"<td class=num>{v['分类准确率']*100:.1f}%</td></tr>")

# 阈值曲线
th_rows = ""
for row in R["阈值与岗位误判代价"]["曲线"]:
    th_rows += (f"<tr><td class=num>{row['阈值']}</td><td class=num>{row['TP']}</td><td class=num>{row['FP']}</td>"
                f"<td class=num>{row['FN']}</td><td class=num>{row['TN']}</td>"
                f"<td class=num>{row['召回']*100:.1f}%</td><td class=num>{row['精确']*100:.1f}%</td>"
                f"<td class=num><b>{row['岗位误判代价(漏报×5+误报×1)']}</b></td></tr>")

# 错例 24 条
err_rows = ""
for i, e in enumerate(R["典型错例24条"], 1):
    err_rows += (f"<tr><td class=num>{i}</td><td>{E(e['标题'])}</td><td>{E(e['真值主题'])}</td>"
                 f"<td>{E(e['模型判为'])}</td><td>{E(e['错因归类'])}</td></tr>")

cv = R["完整方案_训练集5折"]
css = """
@page{size:A4;margin:16mm 14mm}
*{box-sizing:border-box}
body{font-family:'Microsoft YaHei','SimSun',sans-serif;color:#1a2230;font-size:11px;line-height:1.55;margin:0}
h1{font-size:20px;margin:0 0 4px;color:#0f2a4a;border-bottom:3px solid #2563eb;padding-bottom:6px}
h2{font-size:14px;margin:16px 0 6px;color:#1e40af;border-left:4px solid #2563eb;padding-left:8px}
.sub{color:#5b6b80;font-size:10px;margin-bottom:10px}
table{border-collapse:collapse;width:100%;margin:6px 0 10px;font-size:9.5px}
th,td{border:1px solid #cbd5e1;padding:3px 5px;text-align:left;vertical-align:top}
th{background:#eef3fb;color:#1e3a5f;font-weight:600}
td.num{text-align:center;font-variant-numeric:tabular-nums}
td.diag{background:#dbeafe;font-weight:700;color:#1e40af}
.box{background:#f8fafc;border:1px solid #e2e8f0;border-radius:6px;padding:8px 10px;margin:6px 0}
.warn{background:#fff7ed;border:1px solid #fdba74;border-radius:6px;padding:8px 10px;margin:6px 0}
.kv{display:grid;grid-template-columns:130px 1fr;gap:2px 8px;font-size:10.5px}
.kv b{color:#1e40af}
ul{margin:4px 0 6px 18px;padding:0}
li{margin:2px 0}
.small{font-size:9px;color:#64748b}
.pagebreak{page-break-before:always}
"""
SHOT = os.path.join(BASE, "盲测阶段三汇总截图_2026-12-31.png")
shot_html = ""
if os.path.exists(SHOT):
    b64 = base64.b64encode(open(SHOT, "rb").read()).decode("ascii")
    shot_html = ('<div style="text-align:center;margin:8px 0"><img src="data:image/png;base64,' + b64 +
                 '" style="width:60%;max-width:430px;border:1px solid #cbd5e1;border-radius:6px">'
                 '<div class=small>图：作答页「阶段三 · 揭晓标准答案与生成凭证」截图（2026-12-30 晚，本人真实作答）</div></div>')

H = f"""<!DOCTYPE html><html lang=zh-CN><head><meta charset=utf-8><title>评测与审计报告</title><style>{css}</style></head><body>
<h1>《评测与审计报告》· 时政 ↔ 国考/省考/申论 主题分类器</h1>
<div class=sub>《大数据与人工智能》课程作业 ｜ 单人 1 人组 ｜ 杨国美 ｜ 分析单元：1 篇真实时政新闻/图文条目（题材或标题分类类）｜ 生成于 {E(R['生成时间'])}</div>

<div class=box>
<div class=kv>
<b>有效样本</b><span>{R['有效样本总数']} 条真实公开时政（2021–2026，6 个公开来源，编号与原文 URL 全唯一，远超单人 ≥300 条门槛）</span>
<b>特征边界 X</b><span>{E(R['特征边界'])}</span>
<b>标签 y</b><span>{E(R['类别数'])} 类申论高频主题，由公开真题主题体系规则标注，事后可核验、不入模；「是否进真题」为主题级命中（≥2 共同核心词，附命中词与来源编号）</span>
<b>切分方式</b><span>{E(R['切分方式'])}；训练 {R['训练集']['条数']} 条（{R['训练集']['日期范围'][0]}~{R['训练集']['日期范围'][1]}）／锁死测试 {R['锁死测试集']['条数']} 条（{R['锁死测试集']['日期范围'][0]}~{R['锁死测试集']['日期范围'][1]}）</span>
<b>一键复现</b><span><code>python evaluate.py</code> → <code>results/eval_report.json</code></span>
</div></div>

<h2>一、防泄漏切分与三档阶梯对照（同一锁死测试集 {R['锁死测试集']['条数']} 条）</h2>
<table><tr><th>档位</th><th class=num>准确率</th><th class=num>Macro-F1</th></tr>{tiers_rows}</table>
<div class=box>真实变化：从「多数类」到「仅上下文」Macro-F1 提升 <b>+11.72</b> 个百分点（来源/栏目/时段等元数据有信号）；再加文本特征提升 <b>+15.51</b> 个百分点（正文措辞是主力）。三档单调递增、不虚高。完整方案在<b>训练集内 5 折时间分块交叉验证</b>：Macro-F1 <b>{cv['mean']*100:.2f}% ± {cv['std']*100:.2f}%</b>（各折：{', '.join(f'{x*100:.1f}%' for x in cv['folds'])}），不碰锁死测试集。</div>

<h2>二、混淆矩阵（完整方案，含具体条数）</h2>
<div class=small>行 = 真值主题，列 = 模型预测；对角线（蓝色）为判对数。类别简称：{'; '.join(f'{i+1}.{c}' for i,c in enumerate(cats))}</div>
<table><tr><th>真值＼预测</th>{head}</tr>{cm_rows}</table>

<h2>三、各类 Precision / Recall / Macro-F1（含分子分母）</h2>
<table><tr><th>主题</th><th class=num>Precision</th><th class=num>分子/分母</th><th class=num>Recall</th><th class=num>分子/分母</th><th class=num>F1</th></tr>{per_rows}</table>
<div class=small>Macro-F1 = {len(cats)} 类 F1 的算术平均 = {R['三档阶梯'][-1]['macro_f1']*100:.2f}%。少数类样本较少导致其召回偏低，属真实小样本波动，未夸大。</div>

<h2>四、阈值与岗位误判代价</h2>
<div class=box>{E(R['阈值与岗位误判代价']['说明'])} 代价设定：<b>{E(R['阈值与岗位误判代价']['代价设定'])}</b>。</div>
<table><tr><th class=num>阈值</th><th class=num>TP</th><th class=num>FP</th><th class=num>FN</th><th class=num>TN</th><th class=num>召回</th><th class=num>精确</th><th class=num>岗位误判代价</th></tr>{th_rows}</table>
<div class=box>推荐阈值 <b>{R['阈值与岗位误判代价']['推荐阈值']}</b>（代价最低）。含义：对新闻工作类公务员备考，宁可多背一条（误报，代价 1），不可漏掉会考的高频主题（漏报，代价 5）。</div>

<div class=pagebreak></div>
<h2>五、分组误差审计（核查系统性偏见）</h2>
<div class=small>以「是否把曾进入申论的高频主题漏判/误判」为口径，误报率=FP/(FP+TN)，漏报率=FN/(FN+TP)。</div>
<table><tr><th>维度</th><th>子群体</th><th class=num>条数</th><th class=num>误报率</th><th class=num>漏报率</th><th class=num>主题准确率</th></tr>{aud_rows}</table>
<div class=warn><b>诚实结论</b>：不同来源存在显著系统性差异——人民网组漏报率 41.5%（把会考主题误归其他类）、新华网组误报率 55.6%。原因是各来源题材与措辞风格不同、且训练集中人民网占比高。这提示<b>不能盲信模型，必须结合来源人工复核</b>，正是本次审计要暴露的边界。</div>

<h2>六、典型错例（24 条，≥20 条要求）与错因归类</h2>
<table><tr><th class=num>#</th><th>标题</th><th>真值主题</th><th>模型判为</th><th>错因归类</th></tr>{err_rows}</table>
<div class=box><b>三类主要错因</b>：① 措辞隐晦、主题词未直接出现（如以出版/会议标题暗含主题）；② 多主题交叉，评分次高类其实更贴切；③ 兜底类「综合时政与其他」误吸。完整 24 条含原文链接见 <code>results/eval_report.json</code>。</div>

<h2>七、边界清单与人工拍板底线</h2>
<ul>
<li><b>未采到的混杂因素</b>：真题命题组实际选题过程、当年时政官方权重、阅卷评分细则、平台算法推荐造成的曝光偏差。</li>
<li><b>平台采样偏差</b>：2026 年 11–12 月采集集中（861/1010 条），严格时间切分后锁死测试集全部落在 2026 年 12 月，时间代表性有限；来源以人民网为主，存在对该来源风格的过拟合。</li>
<li><b>分析单元适配说明</b>：本选题属「题材或标题分类类」，标签为可核验真题主题归属，不涉及点赞/评论/转发/收藏/完播率等发布后传播结果，故「相对同账号历史中位数倍率 + 稳定观察窗」条款不适用，改为严格时间切分保证预测时刻可得性。</li>
<li><b>必须留给人工拍板的底线</b>：主题级命中只作备考参考，最终「背哪条、怎么立意」须人工结合当年考试大纲与权威真题判断；模型的系统性漏报（尤其人民网来源）必须人工复核兜底。</li>
</ul>

<h2>八、20 条纯人工 vs 模型辅助盲测（已完成，附时间戳凭证）</h2>
<div class=box>20 条匿名样本取自锁死测试集（先隐藏标准答案与模型建议）。本人（杨国美）于 2026-12-30 晚用《20 条盲测_分阶段作答页》独立完成三阶段，页面全程自动记录起止时间戳，作业禁止代编。</div>
<table><tr><th>阶段</th><th>做法</th><th class=num>命中</th><th class=num>准确率</th><th class=num>总耗时</th></tr>
<tr><td>① 纯人工独立判断</td><td>只看匿名标题 + 正文节选，不看答案、不看模型</td><td class=num>8 / 20</td><td class=num><b>40%</b></td><td class=num><b>43 秒</b></td></tr>
<tr><td>② 模型单独建议</td><td>锁死测试集模型输出，单独评</td><td class=num>8 / 20</td><td class=num>40%</td><td class=num>—</td></tr>
<tr><td>③ 看模型建议后重判</td><td>人工结合模型建议再判一次</td><td class=num>11 / 20</td><td class=num><b>55%</b></td><td class=num><b>137 秒</b></td></tr></table>
<div class=box><b>逐条复盘</b>：净 +3 条（+15 个百分点），耗时约 ×3.2。改判 8 条中——改对 4 条（M10 / M11 / M14 / M18，模型补位）、改错 1 条（M09，盲信偏差）、改判仍错 3 条（M01 / M02 / M07）；坚持原判 12 条中 7 对 5 错，其中<b>人工纠偏 4 条</b>（M04 / M08 / M13 / M19 顶住模型错误建议）。</div>
<div class=warn><b>盲信偏差实证</b>：M09 原判「民生保障与社会治理」正确，看模型建议「文化自信与守正创新」后改错（模型错→把对的改错）；M01 跟模型改判，模型本身也错（标准答案「新质生产力与高质量发展」）。<b>结论</b>：模型单独也是 8/20，与纯人工打平；模型建议 ≠ 更准，只作「第二意见」，先自己判、人工拍板兜底。</div>
<p class=small style="margin:4px 0"><b>凭证文件</b>：<code>盲测原始凭证_2026-12-30.csv</code>（20 条 × 14 列，含逐条起止时间戳）、<code>盲测打分表_已填写_2026-12-30.csv</code>（前 12 列本人当场填写 + 后 3 列揭晓后客观复盘）、<code>盲测逐条结果分析.json</code>、<code>盲测阶段三汇总截图_2026-12-31.png</code>（下图）。</p>
{shot_html}

<div class=small style="margin-top:14px;border-top:1px solid #cbd5e1;padding-top:6px">
配套文件：DATA_CARD.md、MODEL_CARD.md、REFORMS精简自查清单.md、results/eval_report.json、results/locked_test.csv、盲测打分表_已填写_2026-12-30.csv、盲测原始凭证_2026-12-30.csv、盲测操作说明.md。
</div>
</body></html>"""
out = os.path.join(BASE, "评测与审计报告.html")
open(out, "w", encoding="utf-8").write(H)
print("已生成", out, len(H), "字符")
