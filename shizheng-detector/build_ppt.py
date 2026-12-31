# -*- coding: utf-8 -*-
"""生成 12 月 31 日课堂汇报 PPT（重设计版：卡片看板 + 数字看板 + 抽问附录）。"""
import json, os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

BASE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(BASE, "results", "eval_report.json"), encoding="utf-8"))

W, H = 13.333, 7.5
ML = 0.62
CW = W - 2 * ML

NAVY = "0F2A4A"; NAVY2 = "1B3D63"; INK = "1E293B"; GRAY = "64748B"; MUTED = "8A9AAE"
LINE = "D8E1EB"; BG = "F4F7FA"; WHITE = "FFFFFF"
RED = "C0392B"; RED_BRIGHT = "E0574B"; RED_SOFT = "FBECE9"
BLUE = "1D4ED8"; BLUE_SOFT = "E9F0FE"; TEAL = "0F766E"; TEAL_SOFT = "E1F0ED"
AMBER = "B45309"; AMBER_SOFT = "FFF2DB"; SLATE_SOFT = "EEF2F7"


def C(h):
    return RGBColor.from_string(h)


prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]


def _ea(run, name="Microsoft YaHei"):
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = etree.SubElement(rPr, qn('a:ea'))
    ea.set('typeface', name)


def bg(slide, color=BG):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C(color)


def shape(slide, kind, x, y, w, h, fill=None, line=None, lw=0.75, adj=None):
    sp = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.shadow.inherit = False
    if fill:
        sp.fill.solid(); sp.fill.fore_color.rgb = C(fill)
    else:
        sp.fill.background()
    if line:
        sp.line.color.rgb = C(line); sp.line.width = Pt(lw)
    else:
        sp.line.fill.background()
    if adj is not None and len(sp.adjustments) > 0:
        sp.adjustments[0] = adj
    return sp


def rrect(slide, x, y, w, h, fill=WHITE, line=LINE, lw=0.75, r=0.1):
    adj = min(0.5, r / max(0.01, min(w, h)))
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, line, lw, adj=adj)


def rect(slide, x, y, w, h, fill=LINE):
    return shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, fill=fill, line=None)


def oval(slide, x, y, w, h, fill, line=None, lw=0.75):
    return shape(slide, MSO_SHAPE.OVAL, x, y, w, h, fill, line, lw)


def txt(slide, x, y, w, h, content, size=13, bold=False, color=INK,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.12, font="Microsoft YaHei"):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, ln in enumerate(content.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = C(color)
        r.font.name = font
        _ea(r, font)
    return box


def paras(slide, x, y, w, h, items, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = it.get('align', PP_ALIGN.LEFT)
        p.line_spacing = it.get('spacing', 1.1)
        if 'before' in it: p.space_before = Pt(it['before'])
        if 'after' in it: p.space_after = Pt(it['after'])
        for (t, sz, bd, col) in it['runs']:
            r = p.add_run(); r.text = t
            r.font.size = Pt(sz); r.font.bold = bd; r.font.color.rgb = C(col)
            r.font.name = it.get('font', 'Microsoft YaHei')
            _ea(r, it.get('font', 'Microsoft YaHei'))
    return box


def page(kicker, title, num):
    if not isinstance(num, str):
        num = f"{num:02d} / {TOTAL_SLIDES}"
    s = prs.slides.add_slide(BLANK); bg(s, BG)
    rect(s, 0, 0, W, 0.13, fill=NAVY)
    txt(s, ML, 0.4, 9.0, 0.3, kicker, 11.5, True, RED)
    txt(s, ML, 0.66, 10.8, 0.62, title, 24.5, True, NAVY)
    rect(s, ML, 1.36, 0.66, 0.055, fill=RED)
    txt(s, 11.0, 0.4, 1.71, 0.3, num, 10.5, False, MUTED, PP_ALIGN.RIGHT)
    rect(s, ML, 6.98, CW, 0.012, fill=LINE)
    txt(s, ML, 7.06, 8.6, 0.26, "时政 ↔ 国考/省考/申论 主题分类器 ｜ 杨国美 P251012412", 8.5, False, MUTED)
    txt(s, 7.6, 7.06, 5.11, 0.26, "《大数据与人工智能》核心实践 · 2026-12-31", 8.5, False, MUTED, PP_ALIGN.RIGHT)
    return s


TOTAL_SLIDES = 14  # 13 页课堂版 + 1 页课后修订记录（与作业「须补齐第 8 页修订记录」对齐）


def kpi_tile(s, x, y, w, h, value, label, sub, color=NAVY):
    rrect(s, x, y, w, h, WHITE, LINE)
    rect(s, x + 0.001, y + 0.22, 0.055, h - 0.44, fill=color)
    txt(s, x + 0.24, y + 0.11, w - 0.36, 0.62, value, 29, True, color)
    txt(s, x + 0.24, y + 0.76, w - 0.36, 0.28, label, 12.5, True, INK)
    txt(s, x + 0.24, y + 1.05, w - 0.36, 0.26, sub, 10, False, GRAY)


# ============ 1 封面 ============
s = prs.slides.add_slide(BLANK); bg(s, NAVY)
oval(s, 9.4, -1.9, 5.9, 5.9, NAVY2)
oval(s, 11.2, 0.1, 3.2, 3.2, "234A73")
oval(s, 8.85, 1.35, 0.26, 0.26, RED_BRIGHT)
txt(s, 0.9, 1.12, 10.0, 0.36, "《大数据与人工智能》核心实践 · 课堂汇报", 13, False, "A9BBD0")
rect(s, 0.9, 1.7, 0.9, 0.075, fill=RED_BRIGHT)
txt(s, 0.9, 1.92, 11.5, 0.92, "时政 ↔ 国考/省考/申论", 41, True, WHITE)
txt(s, 0.9, 2.78, 11.5, 0.92, "主题分类器", 41, True, WHITE)
txt(s, 0.9, 3.92, 10.8, 0.44, "无泄漏 · 可复现 · 知道自身边界的分类器实验", 18, False, "CBD5E1")

chips = [("1010 条真实时政", "2021–2026 · 6 个公开来源"),
         ("47 项自检全过", "随机种子 20261224"),
         ("0 目标泄漏", "X 只含发布时刻信息")]
for i, (t1, t2) in enumerate(chips):
    cx = 0.9 + i * 3.52
    rrect(s, cx, 4.72, 3.28, 0.86, "1A3B60", "2E5A87", 0.75, r=0.1)
    txt(s, cx + 0.24, 4.84, 2.9, 0.32, t1, 14, True, WHITE)
    txt(s, cx + 0.24, 5.18, 2.9, 0.28, t2, 10, False, "9FB6CE")

txt(s, 0.9, 6.05, 11.4, 0.32, "单人 1 人组 ｜ 杨国美（P251012412） ｜ 2026-12-31", 12.5, False, "CBD5E1")
txt(s, 0.9, 6.46, 11.4, 0.32, "对标岗位：新闻工作类公务员（申论 + 行测常识时政备考）", 12.5, False, "8FA6C0")

# ============ 2 路线 ============
s = page("汇报路线", "今天讲 6 件事，附 2 页临场速答", 2)
road = [
    ("01", "数据与真实性", "1010 条真实时政、6 个公开来源、11 类主题；X 只含发布时刻可得的信息，零目标泄漏"),
    ("02", "切分与三档阶梯", "按发布时间 808 训练 / 202 锁死测试；准确率 33.66% → 44.55% → 50.50%"),
    ("03", "指标与阈值取舍", "11×11 混淆矩阵、P/R 分子分母；漏报×5、误报×1，阈值 0.5 代价最低 205"),
    ("04", "分组审计与边界", "人民网漏报 41.5%、新华网误报 55.6%；24 条错例归为三类错因"),
    ("05", "20 条盲测", "纯人工 40%（43 秒）→ 模型辅助 55%（137 秒）；20 条逐条复盘，人工纠偏 4 条、盲信 1 条"),
    ("06", "GitHub 与复现", "Issue #1 → PR #2 自审留痕；python evaluate.py 一键复算，47 项验证全过"),
]
cw_, ch_, gx_, gy_ = 3.844, 2.1, 0.28, 0.26
for i, (n, ttl, desc) in enumerate(road):
    cx = ML + (i % 3) * (cw_ + gx_)
    cy = 1.66 + (i // 3) * (ch_ + gy_)
    rrect(s, cx, cy, cw_, ch_, WHITE, LINE)
    txt(s, cx + 0.28, cy + 0.2, 1.2, 0.34, n, 17, True, RED)
    rect(s, cx + 0.28, cy + 0.62, 0.42, 0.045, fill=RED)
    txt(s, cx + 0.28, cy + 0.74, cw_ - 0.5, 0.36, ttl, 16, True, NAVY)
    txt(s, cx + 0.28, cy + 1.16, cw_ - 0.5, 0.82, desc, 11, False, GRAY)
txt(s, ML, 6.36, CW, 0.32,
    "老师现场抽问时可直接跳页：附录 A 抽问速答卡（第 12 页）｜ 附录 B 数字口径速查（第 13 页）｜ 附录 C 课后修订记录（第 14 页）",
    11, False, GRAY)

# ============ 3 数据与真实性 ============
s = page("01 / 数据与真实性", "分析单元、样本与标签，全部可点开核对", 3)
tiles = [
    ("1010", "有效公开样本", "2021–2026 · 6 个公开来源", NAVY),
    ("6", "个公开来源", "人民网 / 新华网 / 中国政府网等", NAVY),
    ("11", "类申论主题", "10 类高频主题 + 1 个兜底类", NAVY),
    ("0", "目标泄漏", "无点赞 / 评论 / 转发等发布后字段", TEAL),
]
tw_ = (CW - 3 * 0.24) / 4
for i, (v, lb, sb, col) in enumerate(tiles):
    kpi_tile(s, ML + i * (tw_ + 0.24), 1.62, tw_, 1.42, v, lb, sb, col)

# 左卡：分析单元与标签
rrect(s, ML, 3.24, 5.92, 3.5, WHITE, LINE)
txt(s, ML + 0.3, 3.44, 4.0, 0.28, "分析单元与标签怎么来", 12, True, RED)
paras(s, ML + 0.3, 3.84, 5.36, 2.76, [
    {'runs': [("· 1 行 = 1 篇真实时政新闻 / 图文条目", 12.5, False, INK)], 'after': 5},
    {'runs': [("（对齐作业「题材或标题分类类」）", 11, False, GRAY)], 'after': 8},
    {'runs': [("· 标签 y：11 类主题，来自公开真题主题体系", 12.5, False, INK)], 'after': 5},
    {'runs': [("（exam_topics.json：32 条公开真题主题 + 6 类常识）", 11, False, GRAY)], 'after': 8},
    {'runs': [("· 「是否进入真题」= 主题级命中：≥2 个共同核心词，", 12.5, False, INK)], 'after': 2},
    {'runs': [("附命中词与来源编号，可当场翻给老师看", 11, False, GRAY)], 'after': 8},
    {'runs': [("· 脱敏原表 / 清洗表分离，组内 + 全局去重；", 12.5, False, INK)], 'after': 2},
    {'runs': [("stable_id 与原文 URL 全唯一，条条可点开核对", 11, False, GRAY)], 'after': 8},
    {'runs': [("· 门槛：单人 ≥300 条 → 实际 1010 条，约 3.4 倍", 12.5, True, TEAL)], 'after': 0},
])

# 右卡：预答抽问①
rrect(s, 6.79, 3.24, 5.92, 3.5, BLUE_SOFT, "B8CDF7")
txt(s, 7.06, 3.44, 5.4, 0.28, "预答 · 抽问① 特征可得性", 11.5, True, BLUE)
txt(s, 7.06, 3.78, 5.4, 0.36, "“这一列在预测那一刻拿得到吗？”", 14.5, True, NAVY)
paras(s, 7.06, 4.26, 5.38, 2.2, [
    {'runs': [("X 只含 ", 12, False, INK), ("标题 / 正文 / 来源 / 栏目 / 发布日期 / 篇幅 / 标题标志词", 12, True, NAVY),
              ("——全是发布那一刻就有的信息。", 12, False, INK)], 'after': 7},
    {'runs': [("topic", 12, True, NAVY), (" 只作 y 标签，明写「禁入 X」，事后算分用。", 12, False, INK)], 'after': 7},
    {'runs': [("数据源根本没有点赞、评论、转发、收藏、完播率这类发布后字段", 12, True, RED),
              (" → 源头就不可能偷看未来，零目标泄漏。", 12, False, INK)], 'after': 0},
])
txt(s, 7.06, 6.28, 5.4, 0.28, "证据：DATA_CARD.md 第 4 节字段表（逐列标了「发布前 / 发布后」）", 10, True, BLUE)

# ============ 4 切分与三档阶梯 ============
s = page("02 / 防泄漏切分", "时间切分 + 三档阶梯：让分数不虚高", 4)
txt(s, ML, 1.52, 8.0, 0.26, "按 publish_date 严格时间切分，不打乱、不对测试集调参", 10.5, False, GRAY)
# 时间条
rrect(s, ML, 1.84, 9.62, 0.74, BLUE_SOFT, "9DB8EE", r=0.06)
txt(s, ML + 0.24, 1.94, 9.1, 0.26, "训练 808 条 ｜ 2021-01 → 2026-12-21 ｜ 5 折时间分块调试", 11.5, True, NAVY)
txt(s, ML + 0.24, 2.2, 9.1, 0.24, "占比 80% · 只在训练集内调参", 9.5, False, GRAY)
rrect(s, 10.28, 1.84, 2.43, 0.74, RED_SOFT, "E4A69D", r=0.06)
txt(s, 10.4, 1.93, 2.2, 0.3, "锁死测试 202 条", 11.5, True, RED)
txt(s, 10.4, 2.22, 2.2, 0.24, "2026-12-21 → 24 · 不碰", 9, False, GRAY)

txt(s, 10.9, 2.72, 1.8, 0.24, "Macro-F1 较上一档", 9.5, False, MUTED, PP_ALIGN.RIGHT)
tiers = [
    ("1", "① 最笨基线（多数类）", "全部猜「综合时政与其他」", "33.66%", "4.58%", "基准", MUTED),
    ("2", "② 仅上下文基线", "来源 / 栏目 / 时段 / 篇幅 / 形式", "44.55%", "16.30%", "+11.72 pt", BLUE),
    ("3", "③ 上下文 + 文本（完整方案）", "叠加字符 n-gram 朴素贝叶斯 + Laplace 平滑", "50.50%", "31.81%", "+15.51 pt", RED),
]
ty = 2.98
for (idx, name, desc, acc, f1, delta, col) in tiers:
    rrect(s, ML, ty, CW, 0.96, WHITE, LINE)
    oval(s, ML + 0.24, ty + 0.27, 0.42, 0.42, col)
    txt(s, ML + 0.24, ty + 0.31, 0.42, 0.32, idx, 13, True, WHITE, PP_ALIGN.CENTER)
    txt(s, ML + 0.82, ty + 0.14, 4.9, 0.34, name, 14.5, True, NAVY)
    txt(s, ML + 0.82, ty + 0.52, 4.9, 0.28, desc, 10.5, False, GRAY)
    txt(s, 6.3, ty + 0.14, 2.0, 0.24, "准确率", 9.5, False, GRAY)
    txt(s, 6.3, ty + 0.36, 2.2, 0.5, acc, 21, True, NAVY)
    txt(s, 8.8, ty + 0.14, 2.0, 0.24, "Macro-F1", 9.5, False, GRAY)
    txt(s, 8.8, ty + 0.36, 2.2, 0.5, f1, 21, True, col if idx != "1" else NAVY)
    txt(s, 11.0, ty + 0.24, 1.6, 0.44, delta, 12.5 if idx != "1" else 11, True,
        RED if idx != "1" else MUTED, PP_ALIGN.RIGHT)
    ty += 1.12

txt(s, ML, 6.46, CW, 0.3,
    "训练集内 5 折 Macro-F1：24.41% ± 4.81%（只在训练集做，不碰锁死测试）｜ 元数据有信号，正文措辞是判定主力，不夸大波动",
    10.5, False, GRAY)

# ============ 5 指标与阈值 ============
s = page("03 / 指标与阈值", "混淆矩阵、P/R 与岗位代价：阈值怎么定", 5)
tw2 = (5.58 - 0.2) / 2
met = [
    ("50.50%", "准确率", "锁死测试 202 条", NAVY),
    ("31.81%", "Macro-F1", "11 类等权平均", NAVY),
    ("72.2%", "精确率 Precision", "78 ÷ 108（阈值 0.5）", BLUE),
    ("69.0%", "召回率 Recall", "78 ÷ 113（阈值 0.5）", BLUE),
]
for i, (v, lb, sb, col) in enumerate(met):
    cx = ML + (i % 2) * (tw2 + 0.2)
    cy = 1.62 + (i // 2) * 1.62
    kpi_tile(s, cx, cy, tw2, 1.46, v, lb, sb, col)

rrect(s, ML, 4.98, 5.58, 1.32, WHITE, LINE)
txt(s, ML + 0.28, 5.12, 5.0, 0.26, "报告里还给了", 11, True, RED)
txt(s, ML + 0.28, 5.42, 5.04, 0.78,
    "11×11 混淆矩阵（含具体条数）· 每类 P / R / F1 的分子分母 · 训练集 5 折 24.41% ± 4.81% → results/eval_report.json",
    10.5, False, INK, spacing=1.2)

# 右卡：2x2 二元判定
rrect(s, 6.42, 1.62, 6.29, 4.68, WHITE, LINE)
txt(s, 6.7, 1.78, 5.7, 0.3, "阈值 0.5 的二元判定（是否「曾进申论的高频主题」）", 11.5, True, NAVY)
quads = [
    ("TP · 命中", "78", "该考也标了会考", TEAL_SOFT, TEAL),
    ("FP · 误报 ×1 代价", "30", "不该考被标成会考", RED_SOFT, RED),
    ("FN · 漏报 ×5 代价", "35", "该考主题被漏掉", RED_SOFT, RED),
    ("TN · 正确排除", "59", "不该考也没标", SLATE_SOFT, NAVY),
]
qw = 2.78; qh = 1.36
for i, (lb, v, sb, fl, col) in enumerate(quads):
    cx = 6.7 + (i % 2) * (qw + 0.22)
    cy = 2.22 + (i // 2) * (qh + 0.18)
    rrect(s, cx, cy, qw, qh, fl, None)
    txt(s, cx + 0.2, cy + 0.12, qw - 0.3, 0.24, lb, 10.5, True, col)
    txt(s, cx + 0.2, cy + 0.42, 1.4, 0.6, v, 30, True, col)
    txt(s, cx + 1.15, cy + 0.72, qw - 1.3, 0.4, sb, 9.5, False, GRAY)
txt(s, 6.7, 5.24, 5.75, 0.34, "代价 = 漏报 × 5 + 误报 × 1 = 35×5 + 30 = 205", 13.5, True, RED)
txt(s, 6.7, 5.62, 5.75, 0.5,
    "8 档阈值（0.1–0.8）全部扫过：召回 69.0% 稳定，精确 71–72%，0.5 代价最低；模型对阈值不敏感。",
    10.2, False, GRAY, spacing=1.15)

rrect(s, ML, 6.42, CW, 0.42, RED_SOFT, None)
txt(s, ML + 0.22, 6.5, CW - 0.44, 0.28,
    "一句话：宁可多背不可漏背（漏背代价 5 倍），但 30 误报 + 35 漏报 = 32.2% 必须人工复核兜底。",
    11.2, True, RED)

# ============ 6 分组审计 ============
s = page("04 / 分组审计", "主动暴露偏见：分组误差与边界清单", 6)
# 两张审计卡
aud = [
    ("来源审计 · 人民网", "漏报率 41.5%", "会考主题被漏掉（代价 ×5）", 0.415, RED, RED_SOFT, "E6B4AC"),
    ("来源审计 · 新华网", "误报率 55.6%", "不该考的被标成会考，白花备考时间", 0.556, AMBER, AMBER_SOFT, "EAC78F"),
]
for i, (lb, big, sb, ratio, col, fl, ln) in enumerate(aud):
    cx = ML + i * 6.17
    rrect(s, cx, 1.62, 5.92, 1.78, fl, ln)
    txt(s, cx + 0.3, 1.76, 5.2, 0.26, lb, 11, True, col)
    txt(s, cx + 0.3, 2.06, 5.3, 0.56, big, 26, True, col)
    txt(s, cx + 0.3, 2.66, 5.3, 0.26, sb, 10.5, False, INK)
    # 比例条
    rrect(s, cx + 0.3, 3.0, 5.3, 0.14, WHITE, None, r=0.05)
    rrect(s, cx + 0.3, 3.0, max(0.2, 5.3 * ratio), 0.14, col, None, r=0.05)

cols = [
    ("24 条错例 → 三类错因", RED, [
        "· 措辞隐晦、主题词未直接出现 —— 11 条",
        "· 兜底类误吸 —— 7 条",
        "· 多主题交叉、次高类更贴切 —— 6 条",
        "每条都带原文链接，见 results/eval_report.json",
    ]),
    ("没采到的混杂因素", AMBER, [
        "· 命题组实际选题与官方时政权重",
        "· 阅卷细则与评分偏好",
        "· 平台推荐机制带来的采样偏差",
        "· 2026 年 11–12 月集中采集，测试集全落 2026-12",
    ]),
    ("人工拍板底线", TEAL, [
        "· 主题级命中只作备考参考，不做押题",
        "· 背哪条、怎么立意：人工结合大纲与权威真题",
        "· 模型只做初筛，不做预言",
        "· 主动披露 9 条跨集近重复：剔除后 50.50% → 48.70%",
    ]),
]
colw = 3.85
for i, (ttl, col, items) in enumerate(cols):
    cx = ML + i * (colw + 0.27)
    rrect(s, cx, 3.56, colw, 2.66, WHITE, LINE)
    rect(s, cx + 0.28, 3.78, 0.3, 0.05, fill=col)
    txt(s, cx + 0.28, 3.9, colw - 0.5, 0.3, ttl, 12.5, True, NAVY)
    paras(s, cx + 0.28, 4.3, colw - 0.5, 1.82,
          [{'runs': [(it, 10.3, False, INK if k < 3 else GRAY)], 'after': 6} for k, it in enumerate(items)])
txt(s, ML, 6.4, CW, 0.3,
    "诚实结论：不同来源题材与措辞不同，模型对人民网存在系统性漏报 → 人工复核兜底是设计前提，不是补丁。",
    10.8, False, GRAY)

# ============ 7 盲测总览 ============
s = page("05 / 20 条盲测", "纯人工 40% vs 人机 55%：提分 3 条，也会带偏", 7)
bt = [
    ("① 纯人工独立判断", "40%", "8 / 20", "耗时 43 秒", 0.40, NAVY, WHITE, LINE, "先只看匿名样本，独立判断"),
    ("② 模型单独建议", "40%", "8 / 20", "锁死测试集", 0.40, TEAL, TEAL_SOFT, "A9D4CC", "不给人工，只看模型建议"),
    ("③ 看完模型后重判", "55%", "11 / 20", "耗时 137 秒", 0.55, BLUE, BLUE_SOFT, "B8CDF7", "净 +3 条（+15 pt），耗时 ×3.2"),
]
cw3 = (CW - 2 * 0.24) / 3
for i, (lb, big, frac, tm, ratio, col, fl, ln, sub) in enumerate(bt):
    cx = ML + i * (cw3 + 0.24)
    rrect(s, cx, 1.62, cw3, 2.34, fl, ln)
    txt(s, cx + 0.3, 1.76, cw3 - 0.5, 0.26, lb, 11, True, col)
    txt(s, cx + 0.3, 2.06, 1.6, 0.8, big, 36, True, col)
    txt(s, cx + 1.78, 2.08, 1.5, 0.34, frac, 14.5, True, INK)
    txt(s, cx + 1.78, 2.42, cw3 - 1.95, 0.28, tm, 11, False, GRAY)
    txt(s, cx + 0.3, 2.86, cw3 - 0.5, 0.26, sub, 9.8, False, GRAY)
    rrect(s, cx + 0.3, 3.44, cw3 - 0.6, 0.18, WHITE, None, r=0.06)
    rrect(s, cx + 0.3, 3.44, max(0.2, (cw3 - 0.6) * ratio), 0.18, col, None, r=0.06)

rrect(s, ML, 4.14, 5.92, 2.12, WHITE, LINE)
txt(s, ML + 0.3, 4.28, 5.3, 0.28, "盲信偏差：把对的改错，也跟着错到底", 11.5, True, RED)
paras(s, ML + 0.3, 4.6, 5.36, 1.56, [
    {'runs': [("M09 ", 10.6, True, RED), ("本来判对「民生保障」，看模型「文化自信」后改错 —— 把对的改错。", 10.6, False, INK)], 'after': 5},
    {'runs': [("M01 ", 10.6, True, RED), ("原判「法治政府」，跟模型改「党的创新理论」，标准答案却是「新质生产力」—— 模型错、我也错。", 10.6, False, INK)], 'after': 5},
    {'runs': [("结论：模型建议 ≠ 更准；先自己判，再拿它当第二意见。", 10.6, True, NAVY)], 'after': 0},
])

rrect(s, 6.79, 4.14, 5.92, 2.12, WHITE, LINE)
txt(s, 7.09, 4.28, 5.3, 0.28, "反思与凭证", 11.5, True, TEAL)
paras(s, 7.09, 4.6, 5.34, 1.56, [
    {'runs': [("· 净 +3 条（+15 pt），但慢 3.2 倍、1 条对的被带错 → 只作「第二意见」", 10.4, False, INK)], 'after': 5},
    {'runs': [("· 20 条匿名样本来自锁死测试集，先纯人工 43 秒、再看模型重判 137 秒", 10.4, False, INK)], 'after': 5},
    {'runs': [("· 凭证：带时间戳的逐条 CSV（20 条 × 14 列）+ 阶段三汇总截图", 10.4, False, INK)], 'after': 0},
])
txt(s, ML, 6.4, CW, 0.3,
    "一句话：人工判断才是最终兜底——模型只负责提醒，拍板的人是你。", 10.8, False, GRAY)

# ============ 8 盲测逐条复盘（人工判断这一面） ============
BI = json.load(open(os.path.join(BASE, "盲测逐条结果分析.json"), encoding="utf-8"))
s = page("05 / 20 条盲测 · 逐条复盘", "20 条逐条看：人工判断哪里对、哪里被带偏", 8)
txt(s, ML, 1.5, 7.0, 0.28,
    "每格：人工初始判断（✓ 对 / ✗ 错）｜ 下方为看模型后的重判 ｜ 粗框 = 改判", 10.3, False, GRAY)
grid_x, grid_y = ML, 1.92
cw_, ch_, gx_, gy_ = 1.28, 0.92, 0.10, 0.10
for i, it in enumerate(BI["items"]):
    x = grid_x + (i % 5) * (cw_ + gx_)
    y = grid_y + (i // 5) * (ch_ + gy_)
    good = it["人工初始命中"]; changed = it["改判"]; after = it["重判命中"]
    if changed:
        kind = it["类型"]
        fl, ln, lw = WHITE, (BLUE if kind == "改对·模型补位" else (RED if kind == "改错·盲信" else AMBER)), 1.6
    else:
        fl, ln, lw = (TEAL_SOFT, "A9D4CC", 0.75) if good else (RED_SOFT, "E6B4AC", 0.75)
    rrect(s, x, y, cw_, ch_, fl, ln, lw, r=0.08)
    txt(s, x + 0.12, y + 0.08, 0.6, 0.26, it["id"], 10.5, True, NAVY)
    txt(s, x + cw_ - 0.44, y + 0.03, 0.34, 0.34, "✓" if good else "✗", 16.5, True, TEAL if good else RED, PP_ALIGN.RIGHT)
    tag = "重判 " + ("✓" if after else "✗")
    if changed:
        tag += " · 改判"
        tcol = BLUE if it["类型"] == "改对·模型补位" else (RED if it["类型"] == "改错·盲信" else AMBER)
    else:
        tcol = MUTED
    txt(s, x + 0.12, y + 0.58, cw_ - 0.16, 0.26, tag, 8.2, changed, tcol, spacing=1.0)

# 图例
lg_y = 6.04
leg = [("✓", TEAL, TEAL_SOFT, "人工判对 8"), ("✗", RED, RED_SOFT, "人工判错 12"),
       ("改对 4", BLUE, BLUE_SOFT, "模型补位"), ("改错 1", RED, RED_SOFT, "盲信把对的改错"),
       ("改判仍错 3", AMBER, AMBER_SOFT, "跟了模型还是错")]
lx = ML
for mark, col, fl, lab in leg:
    wl = 0.62 if len(mark) <= 2 else 0.96
    rrect(s, lx, lg_y + 0.02, wl, 0.28, fl, col, 0.75, r=0.06)
    txt(s, lx, lg_y + 0.05, wl, 0.24, mark, 8.8, True, col, PP_ALIGN.CENTER)
    txt(s, lx + wl + 0.08, lg_y + 0.05, 1.15, 0.24, lab, 8.8, False, INK)
    lx += wl + 0.08 + 1.15 + 0.12

# 右侧：行为拆解
rx, rw = 7.74, 4.95
rrect(s, rx, 1.56, rw, 1.46, WHITE, LINE)
txt(s, rx + 0.26, 1.7, rw - 0.4, 0.28, "看模型后改判 8 条", 11.5, True, NAVY)
paras(s, rx + 0.26, 2.02, rw - 0.46, 0.96, [
    {'runs': [("改对 4 · 模型补位  ", 10.3, True, BLUE), ("M10 M11 M14 M18", 10.3, False, INK)], 'after': 3},
    {'runs': [("改错 1 · 盲信偏差  ", 10.3, True, RED), ("M09（本对 → 改错）", 10.3, False, INK)], 'after': 3},
    {'runs': [("仍错 3  ", 10.3, True, AMBER), ("M01 M02 M07", 10.3, False, INK)], 'after': 0},
])

rrect(s, rx, 3.12, rw, 1.2, WHITE, LINE)
txt(s, rx + 0.26, 3.26, rw - 0.4, 0.28, "坚持原判 12 条 · 7 对 5 错", 11.5, True, NAVY)
paras(s, rx + 0.26, 3.58, rw - 0.46, 0.74, [
    {'runs': [("人工纠偏 4 条 ", 10.3, True, TEAL), ("顶住模型错误建议：M04 M08 M13 M19", 10.3, False, INK)], 'after': 3},
    {'runs': [("坚持错 5 条 ", 10.3, True, RED), ("M03 M06 M16 M17 M20", 10.3, False, INK)], 'after': 0},
])

rrect(s, rx, 4.42, rw, 1.52, BLUE_SOFT, "B8CDF7")
txt(s, rx + 0.26, 4.54, rw - 0.4, 0.28, "这 20 条说明什么", 11.5, True, BLUE)
paras(s, rx + 0.26, 4.86, rw - 0.46, 1.04, [
    {'runs': [("· 模型单独也是 8/20（40%），和纯人工打平；合起来才 11/20（55%）。", 10.2, False, INK)], 'after': 3},
    {'runs': [("· 改判 8 条里 4 条是错的（1 条把对的改错）→ 盲信有代价。", 10.2, False, INK)], 'after': 3},
    {'runs': [("· 所以：先自己判，模型只当第二意见，人工拍板兜底。", 10.2, True, NAVY)], 'after': 0},
])
txt(s, ML, 6.44, CW, 0.3,
    "原始凭证：盲测原始凭证_2026-12-30.csv（20 条 × 14 列，含逐条起止时间戳）· 阶段三汇总截图 · 盲测逐条结果分析.json",
    10, False, GRAY)

# ============ 8 GitHub ============
s = page("06 / GitHub 留痕", "代码、评测与自审都在线上，可当场打开", 9)
rrect(s, ML, 1.62, CW, 0.82, NAVY, None)
txt(s, ML + 0.32, 1.78, 7.2, 0.3, "github.com/houtiweiwei/big-data-ai-course", 13.5, True, WHITE)
txt(s, 8.0, 1.82, 4.4, 0.28, "76 个合规文件 · 首页已整理成作品集 · 47 项验证全过", 9.5, False, "A9BBD0", PP_ALIGN.RIGHT)

steps = [
    ("① 自检 Issue #1", "严谨评测口径 / 近重复 / 边界复查，已关闭", "已留痕"),
    ("② 自审 PR #2（已合并）", "正文 3084 字 + 自审评论：三处关键否决", "单人组自我复查"),
    ("③ 课后修订 PR #4（已合并）", "12/31 现场意见「没有调用 Python」→ 离线页联动 Python + 内嵌 NB 模型", "12/31 当天合入 main"),
]
for i, (t1, t2, tag) in enumerate(steps):
    cx = ML + i * 4.12
    rrect(s, cx, 2.66, 3.86, 1.3, WHITE, LINE)
    txt(s, cx + 0.26, 2.78, 3.4, 0.3, t1, 13, True, NAVY)
    txt(s, cx + 0.26, 3.1, 3.36, 0.56, t2, 10.3, False, GRAY, spacing=1.15)
    txt(s, cx + 0.26, 3.62, 3.4, 0.24, tag, 9.5, True, TEAL if i < 2 else AMBER)

qs = [
    ("抽问 ① 特征可得性", "指 DATA_CARD 任一列：这一列预测那一刻拿得到吗？",
     "X 全是发布时刻信息（标题/正文/来源/日期/篇幅）；topic 禁入 X；无传播结果字段。", "DATA_CARD.md §4"),
    ("抽问 ② 错例定位", "指 1 个误报或漏报：为什么判错、怎么定位到的？",
     "看「模型前 3」概率 → 回查原文 URL → 对 topic_taxonomy.py 关键词表；24 条错例分 3 类错因。", "eval_report.json"),
    ("抽问 ③ PR 取舍", "指你名下 1 条 PR：为什么这么改、否决了什么？",
     "否决初版随机切分 63.37%（同热点跨集泄漏）→ 改时间切分 50.50%；否决只看准确率。", "PR #2 描述与评论"),
]
for i, (tag, q, a, src) in enumerate(qs):
    cx = ML + i * 4.12
    rrect(s, cx, 4.14, 3.86, 2.16, WHITE, LINE)
    txt(s, cx + 0.26, 4.28, 3.4, 0.26, tag, 11, True, RED)
    txt(s, cx + 0.26, 4.58, 3.4, 0.56, q, 11.3, True, NAVY, spacing=1.15)
    txt(s, cx + 0.26, 5.16, 3.4, 0.82, a, 10, False, INK, spacing=1.18)
    txt(s, cx + 0.26, 5.98, 3.4, 0.24, "证据：" + src, 9, True, TEAL)
txt(s, ML, 6.44, CW, 0.3, "现场三类抽问的完整 30 秒答法 → 翻到附录 A（第 12 页）照着说即可。", 10.8, False, GRAY)

# ============ 9 加分项与长期价值 ============
s = page("07 / 长期价值", "从一条检测，到长期陪跑考公备考", 10)
feats = [
    ("加分项 01", "动态交互网页", "深色星空界面，输入时政真调用分类器：主题 + 置信度分布 + 申论 / 常识命中"),
    ("加分项 02", "单文件离线版", "一个 HTML 双击即开、断网可用；连上 Python 本地服务就现场调 Python 算，连不上自动回退内嵌 NB 模型"),
    ("加分项 03", "未来考题方向预测", "真题频次 + 近 3 年趋势 + 时政密度 → 备考优先级（方向研判，非押题）"),
    ("加分项 04", "每年自动更新", "抓当年新时政 → 补录新真题 → 重训重算 → 47 项验证全过"),
]
fw = (CW - 3 * 0.24) / 4
for i, (tag, ttl, desc) in enumerate(feats):
    cx = ML + i * (fw + 0.24)
    rrect(s, cx, 1.62, fw, 2.36, WHITE, LINE)
    txt(s, cx + 0.26, 1.8, 2.2, 0.26, tag, 10.5, True, RED)
    txt(s, cx + 0.26, 2.12, fw - 0.46, 0.36, ttl, 15, True, NAVY)
    txt(s, cx + 0.26, 2.56, fw - 0.46, 1.24, desc, 10.6, False, GRAY, spacing=1.2)

txt(s, ML, 4.3, 5.0, 0.3, "长期闭环：一个循环，每年自动长大", 12, True, RED)
flow = [("检测单条", "输入陌生时政 → 主题 + 命中依据"),
        ("方向预测", "哪些主题今年更该重点看"),
        ("年度扩充", "新时政 + 新真题自动入库重训"),
        ("自检复现", "verify.py 47 项全过才交付")]
fx = ML
for i, (t1, t2) in enumerate(flow):
    rrect(s, fx, 4.72, 2.68, 1.04, WHITE, LINE)
    rect(s, fx + 0.01, 4.86, 0.05, 0.76, fill=TEAL if i % 2 == 0 else BLUE)
    txt(s, fx + 0.22, 4.86, 2.36, 0.32, t1, 13.5, True, NAVY)
    txt(s, fx + 0.22, 5.2, 2.36, 0.46, t2, 9.3, False, GRAY, spacing=1.12)
    if i < 3:
        txt(s, fx + 2.68, 5.04, 0.36, 0.4, "→", 17, True, MUTED, PP_ALIGN.CENTER)
    fx += 2.68 + 0.3
txt(s, ML, 6.36, CW, 0.3,
    "一句话：不是一次性作业——输入任意时政就能用，每年自动长大，长期陪跑考公备考。", 10.8, False, GRAY)

# ============ 10 复现与提交 ============
s = page("08 / 复现与提交", "一条命令复算，一个压缩包交齐", 11)
rrect(s, ML, 1.62, 5.85, 2.56, NAVY, None)
txt(s, ML + 0.34, 1.82, 5.2, 0.26, "复现命令", 10.5, True, "A9BBD0")
txt(s, ML + 0.34, 2.2, 5.2, 1.34, "cd shizheng-detector\npython evaluate.py\npython verify.py", 14.5, False, "E2E8F0", spacing=1.32, font="Consolas")
txt(s, ML + 0.34, 3.68, 5.2, 0.28, "只用标准库 · 无需联网 · 零第三方依赖 · 47 项全过（+ 离线 6 项 / 联动 15 项）", 10, False, "9FB6CE")

rrect(s, ML, 4.32, 5.85, 1.94, WHITE, LINE)
txt(s, ML + 0.3, 4.46, 5.2, 0.28, "evaluate.py 会复算出什么", 11.5, True, RED)
txt(s, ML + 0.3, 4.8, 5.3, 1.36,
    "三档阶梯 · 11×11 混淆矩阵 · 每类 Precision / Recall / Macro-F1（带分子分母）· 来源 / 篇幅分组审计 · 阈值代价曲线 · 20 条盲测匿名样本",
    11, False, INK, spacing=1.22)

rrect(s, 6.72, 1.62, 5.99, 4.64, WHITE, LINE)
txt(s, 7.02, 1.78, 5.3, 0.3, "学习通交这几样（压缩包 + 文本框）", 11.5, True, RED)
ck = [
    "可运行源代码 + DATA_CARD / MODEL_CARD / README（含 python evaluate.py）",
    "脱敏分析表与结果表：data/ 清洗表、results/eval_report.json",
    "《评测与审计报告》PDF",
    "12 月 31 日课堂汇报 PPT（11 页正文 + 2 页附录 + 1 页课后修订记录）",
    "学习通文本框：GitHub 仓库链接 + 修订 PR 链接",
    "zip 命名：组号_项目简称_分类器建模与评测.zip",
]
paras(s, 7.02, 2.2, 5.42, 3.0,
      [{'runs': [("✓  ", 11.5, True, TEAL), (t, 11, False, INK)], 'after': 10} for t in ck])
txt(s, 7.02, 5.5, 5.4, 0.56,
    "提交包 76 文件 / 8.3MB：不含模型权重、大体积原始数据、盲测答案表，无任何密钥。", 10.3, False, GRAY, spacing=1.18)
txt(s, ML, 6.44, CW, 0.3,
    "老师要现场看：桌面双击「时政检测器·离线保存版.html」→ 输入陌生时政 → 当场出结果（连上 Python 本地服务就现场调 Python 算，连不上自动用内嵌模型兜底，结果区标注来源）。", 10.8, False, GRAY)

# ============ 11 附录 A 抽问速答 ============
s = page("附录 A / 现场抽问", "三类抽问 · 每题 30 秒答法", 12)
qa = [
    ("抽问 ① · 特征可得性", BLUE, BLUE_SOFT, [
        ("「这一列在预测那一刻真的拿得到吗？」", 11.5, True, NAVY),
        ("", 6, False, INK),
        ("· 翻 DATA_CARD 第 4 节字段表，最后一列写明「发布前 / 发布后」。", 10.8, False, INK),
        ("", 5, False, INK),
        ("· X = 标题 / 正文 / 来源 / 栏目 / 发布日期 / 篇幅 / 标题标志词——发布即知。", 10.8, False, INK),
        ("", 5, False, INK),
        ("· topic 只作 y 标签，明写「禁入 X」。", 10.8, False, INK),
        ("", 5, False, INK),
        ("· 数据源没有点赞、评论、转发、完播率等发布后字段 → 源头零泄漏。", 10.8, False, INK),
    ], "证据：DATA_CARD.md 第 4 节 · verify.py 数据检查"),
    ("抽问 ② · 错例定位", RED, RED_SOFT, [
        ("「这个误报 / 漏报，模型为什么判错？怎么定位到的？」", 11.5, True, NAVY),
        ("", 6, False, INK),
        ("· 例：《星火相传：科技强国的首都人才答卷》漏报——真值「人才强国」，被判「文化自信」。", 10.8, False, INK),
        ("", 5, False, INK),
        ("· 为什么错：「出版发行」「首都」把朴素贝叶斯带偏，属「措辞隐晦」（24 条里 11 条）。", 10.8, False, INK),
        ("", 5, False, INK),
        ("· 定位：看「模型前 3」概率 1.0 → 回查原文 URL → 对 topic_taxonomy.py 关键词表。", 10.8, False, INK),
    ], "证据：eval_report.json「典型错例 24 条」· 报告 PDF 第六节"),
    ("抽问 ③ · PR 取舍", TEAL, TEAL_SOFT, [
        ("「指你名下 1 条 PR：为什么这么改、相比初版否决了什么？」", 11.5, True, NAVY),
        ("", 6, False, INK),
        ("· 单人组无法互审 → 按作业改为自我复查，6 条真实 commit 逐条写理由。", 10.8, False, INK),
        ("", 5, False, INK),
        ("· 否决初版随机切分 63.37%（同热点跨训练 / 测试泄漏）→ 改按时间切分 50.50%。", 10.8, False, INK),
        ("", 5, False, INK),
        ("· 否决只看准确率 → 补三档阶梯、Macro-F1、分组审计。", 10.8, False, INK),
    ], "证据：PR #2 描述与评论 · 单人组自我复查与取舍理由.md"),
]
qw3 = 3.86
for i, (ttl, col, fl, lines, src) in enumerate(qa):
    cx = ML + i * (qw3 + 0.27)
    rrect(s, cx, 1.62, qw3, 5.16, WHITE, LINE)
    rrect(s, cx, 1.62, qw3, 0.54, col, None, r=0.08)
    # 覆盖顶部圆角下方补平（避免下半圆角出现白缝）
    rect(s, cx, 1.92, qw3, 0.26, fill=col)
    txt(s, cx + 0.26, 1.72, qw3 - 0.4, 0.34, ttl, 12.5, True, WHITE)
    paras(s, cx + 0.26, 2.36, qw3 - 0.5, 3.9,
          [{'runs': [(t, s_, b, c)], 'after': 0} for (t, s_, b, c) in lines if t is not None])
    txt(s, cx + 0.26, 6.36, qw3 - 0.46, 0.3, src, 8.8, True, col)

# ============ 12 附录 B 数字口径 ============
s = page("附录 B / 数字口径", "每个数字从哪来、怎么复算", 13)
rows = [
    ["数字 / 结论", "含义", "出处（文件 · 字段）", "复算"],
    ["1010 / 808 / 202", "有效样本；训练 / 锁死测试条数", "data/effective_shizheng.csv", "evaluate.py"],
    ["33.66% → 44.55% → 50.50%", "三档阶梯准确率（202 条测试集）", "eval_report.json · 三档阶梯", "evaluate.py"],
    ["4.58% → 16.30% → 31.81%", "三档 Macro-F1（11 类等权）", "eval_report.json · macro_f1", "evaluate.py"],
    ["24.41% ± 4.81%", "训练集内 5 折时间分块 Macro-F1", "eval_report.json · 5 折", "evaluate.py"],
    ["72.2% / 69.0%", "阈值 0.5 的精确率 / 召回率", "eval_report.json · 阈值曲线", "evaluate.py"],
    ["205", "阈值 0.5 的岗位代价（35×5+30）", "eval_report.json · 曲线", "evaluate.py"],
    ["41.5% / 55.6%", "人民网漏报率 / 新华网误报率", "eval_report.json · 分组审计", "evaluate.py"],
    ["9 条 → 48.70%", "跨集近重复剔除后准确率（原 50.50%）", "MODEL_CARD.md 第 2 节", "见报告附录"],
    ["40% / 40% / 55%", "20 条盲测：纯人工 / 模型单独 / 重判", "盲测原始凭证_2026-12-30.csv", "原始凭证"],
    ["8 改判：4 对 / 1 错 / 3 仍错", "人工判断拆解：人工纠偏 4 条、盲信 1 条", "盲测逐条结果分析.json", "见第 8 页"],
    ["47 项", "数据 / 防泄漏 / 口径自检全过", "verify.py 输出", "python verify.py"],
]
colw = [2.35, 4.2, 3.45, 2.09]
tbl = s.shapes.add_table(len(rows), 4, Inches(ML), Inches(1.58), Inches(CW), Inches(0.42 * len(rows))).table
tbl.first_row = False
tbl.horz_banding = False
for j, w_ in enumerate(colw):
    tbl.columns[j].width = Inches(w_)
for i in range(len(rows)):
    tbl.rows[i].height = Inches(0.40 if i else 0.42)
    for j in range(4):
        cell = tbl.cell(i, j)
        cell.margin_left = Inches(0.08); cell.margin_right = Inches(0.06)
        cell.margin_top = Inches(0.02); cell.margin_bottom = Inches(0.02)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.fill.solid()
        cell.fill.fore_color.rgb = C(NAVY if i == 0 else (WHITE if i % 2 else "F6F8FB"))
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.line_spacing = 1.0
        r = p.add_run(); r.text = rows[i][j]
        r.font.size = Pt(9.7 if i else 10.4)
        r.font.bold = (i == 0) or (j == 0 and i > 0)
        r.font.color.rgb = C(WHITE if i == 0 else (NAVY if j == 0 else INK))
        r.font.name = "Microsoft YaHei"
        _ea(r)
txt(s, ML, 6.62, CW, 0.28, "口径统一：全部来自 results/eval_report.json、盲测原始凭证与 verify.py，可当场 `python evaluate.py` 复算。", 10, False, GRAY)

# ============ 13 课后修订记录（与《上线评估路演文稿》第 8 页同一张表） ============
s = page("附录 C / 课后修订", "现场老师指出「没有调用 Python」→ 课后改了哪两处", 14)
txt(s, ML, 1.5, CW, 0.28,
    "12 月 31 日课堂现场：老师看完分类器后只说了「没有调用 Python」这一句，没有其它追问。课后当天完成两处实质修改并验证，模型本身与核心指标未改动。",
    10.6, False, INK)
rrows = [
    ["序号", "现场被指出的问题", "修改对象（特征 / 阈值 / 规则 / 上线结论）", "修改前后变化 / 核验"],
    ["1", "离线 HTML 没有调用 Python，只靠网页内写死的静态规则",
     "离线页新增「动态检测器（Python 本地服务）」联动：先探测 /py-api/ping，再请求 /py-api/analyze",
     "连上显示「Python 实时服务」并标注来源；连不上自动回退内嵌 NB 模型；Python 在线时 11 类分布逐项最大差 0.0000；verify_offline_dynamic.py 15 项 + verify 47 项全过"],
    ["2", "离线兜底也不能只靠静态规则，要能跑真模型",
     "离线页内嵌真实朴素贝叶斯：topic_model.json 只取非默认值 139,909 条 log_prob（vocab 45837 / 训练 808 / 11 类）",
     "verify_offline_nb.py 6 项全过：6 条样本的 NB 主题 / 置信度 / 规则主题 / 11 项融合分布与 Python 逐项一致（容差 1e-4）"],
]
rcolw = [0.62, 3.2, 4.4, 3.87]
rtbl = s.shapes.add_table(len(rrows), 4, Inches(ML), Inches(1.98), Inches(CW), Inches(1.1 * len(rrows))).table
rtbl.first_row = False
rtbl.horz_banding = False
for j, w_ in enumerate(rcolw):
    rtbl.columns[j].width = Inches(w_)
for i in range(len(rrows)):
    rtbl.rows[i].height = Inches(0.46 if i == 0 else 1.16)
    for j in range(4):
        cell = rtbl.cell(i, j)
        cell.margin_left = Inches(0.09); cell.margin_right = Inches(0.07)
        cell.margin_top = Inches(0.04); cell.margin_bottom = Inches(0.04)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.fill.solid()
        cell.fill.fore_color.rgb = C(AMBER if i == 0 else (WHITE if i % 2 else "F6F8FB"))
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.line_spacing = 1.08
        r = p.add_run(); r.text = rrows[i][j]
        r.font.size = Pt(10.2 if i else 10.6)
        r.font.bold = (i == 0) or (j == 0 and i > 0)
        r.font.color.rgb = C(WHITE if i == 0 else (NAVY if j == 0 else INK))
        r.font.name = "Microsoft YaHei"
        _ea(r)

rrect(s, ML, 4.86, CW, 1.86, BLUE_SOFT, "B8CDF7")
txt(s, ML + 0.3, 4.98, 6.0, 0.28, "核验摘要（12-31 当天复核，数据未因修订重算）", 11.5, True, BLUE)
paras(s, ML + 0.3, 5.3, CW - 0.6, 1.36, [
    {'runs': [("① 核验：", 10.6, True, NAVY), ("verify.py 47 项 / verify_offline_nb.py 6 项 / verify_offline_dynamic.py 15 项，全部通过；分布对比逐项最大差 0.0000。", 10.6, False, INK)], 'after': 4},
    {'runs': [("② 口径：", 10.6, True, NAVY), ("三档阶梯取自 2026-12-27 eval_report —— 准确率 50.50%、Macro-F1 31.81%；与本轮修订前一致，未重算。", 10.6, False, INK)], 'after': 4},
    {'runs': [("③ 边界：", 10.6, True, NAVY), ("只改「离线页是否真调模型 / 是否存在真模型」，未改模型本身；盲测与 20 条逐条结果未掺入重算；核心指标保持不变。", 10.6, False, INK)], 'after': 4},
    {'runs': [("④ 留痕：", 10.6, True, NAVY), ("PR #4 已合并到 main（github.com/houtiweiwei/big-data-ai-course/pull/4）。", 10.6, False, INK)], 'after': 0},
])

out = os.path.join(BASE, "12月31日课堂汇报.pptx")
prs.save(out)
print("已生成", out, "共", len(prs.slides._sldIdLst), "页")
