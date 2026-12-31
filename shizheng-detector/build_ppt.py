# -*- coding: utf-8 -*-
"""生成 12 月 31 日课堂汇报 PPT（对齐作业三类现场抽问）。"""
import json, os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

BASE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(BASE, "results", "eval_report.json"), encoding="utf-8"))
prs = Presentation()
prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
NAVY = RGBColor(15, 42, 74); BLUE = RGBColor(37, 99, 235)
DARK = RGBColor(30, 41, 59); GRAY = RGBColor(100, 116, 139)
WHITE = RGBColor(255, 255, 255); LIGHT = RGBColor(238, 243, 251)
ORANGE = RGBColor(234, 88, 12); GREEN = RGBColor(22, 163, 74)


def tb(slide, x, y, w, h, text, size=18, bold=False, color=DARK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = text
    r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
    r.font.name = "Microsoft YaHei"
    return box


def bg(slide, color=WHITE):
    slide.background.fill.solid(); slide.background.fill.fore_color.rgb = color


def header(slide, title, num):
    bg(slide)
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(0.9))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    tb(slide, 0.5, 0.16, 11.5, 0.6, title, 24, True, WHITE)
    tb(slide, 12.3, 0.22, 0.7, 0.5, f"{num}/9", 13, False, RGBColor(191, 219, 254), PP_ALIGN.RIGHT)


def bullets(slide, items, x=0.7, y=1.3, w=12, size=16, gap=0.62):
    for i, it in enumerate(items):
        tb(slide, x, y + i * gap, w, gap, "•  " + it, size, False, DARK)


# 1 封面
s = prs.slides.add_slide(BLANK); bg(s, NAVY)
b = s.shapes.add_shape(1, Inches(0), Inches(2.35), Inches(13.333), Inches(2.7))
b.fill.solid(); b.fill.fore_color.rgb = BLUE; b.line.fill.background()
tb(s, 0.9, 2.55, 11.5, 0.9, "时政 ↔ 国考/省考/申论 主题分类器", 36, True, WHITE)
tb(s, 0.9, 3.55, 11.5, 0.6, "无泄漏 · 可复现 · 知道自身边界的分类器实验", 20, False, RGBColor(219, 234, 254))
tb(s, 0.9, 5.4, 11.5, 0.5, "《大数据与人工智能》课程作业 ｜ 单人 1 人组 ｜ 杨国美", 16, False, RGBColor(191, 219, 254))
tb(s, 0.9, 5.95, 11.5, 0.5, "对标岗位：新闻工作类公务员（申论 + 行测常识时政备考）", 15, False, RGBColor(191, 219, 254))

# 2 分析单元与数据
s = prs.slides.add_slide(BLANK); header(s, "一、分析单元与数据真实性", 2)
bullets(s, [
    "分析单元：1 篇真实时政新闻/图文条目（对齐作业「题材或标题分类类」）",
    "有效样本 1010 条，2021–2026，6 个公开来源（人民网、重要讲话数据库、新华网、中国政府网等），远超单人 ≥300 条门槛",
    "脱敏原表 / 清洗表分离，组内+全局去重，stable_id 与原文 URL 全唯一，条条可点开核对",
    "标签 y：11 类（10 类申论高频主题 + 1 兜底类），由公开真题主题体系标注；「是否进真题」为主题级命中（≥2 共同核心词，附命中词与来源编号）",
    "预先回答抽问①：X 只含预测时刻可得的标题/正文/来源/栏目/日期/篇幅，无点赞评论转发完播率，零目标泄漏",
], size=15.5, gap=0.95)

# 3 切分与三档阶梯
s = prs.slides.add_slide(BLANK); header(s, "二、防泄漏切分与三档阶梯对照", 3)
bullets(s, [
    "按发布时间严格时间切分：早先 808 条训练（2021-01~2026-12-21）／近期 202 条锁死测试（2026-12-21~24），不打乱、不对测试集调参",
    "开发调试只在训练集内做 5 折时间分块交叉验证，与锁死测试集严格隔离",
], size=15, gap=0.75, y=1.2)
t = R["三档阶梯"]
rows = [("档位", "准确率", "Macro-F1")] + [(x["档位"], f"{x['准确率']*100:.2f}%", f"{x['macro_f1']*100:.2f}%") for x in t]
tbl = s.shapes.add_table(len(rows), 3, Inches(0.7), Inches(3.0), Inches(11.9), Inches(2.4)).table
tbl.columns[0].width = Inches(7.5); tbl.columns[1].width = Inches(2.2); tbl.columns[2].width = Inches(2.2)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        c = tbl.cell(i, j); c.text = val
        c.fill.solid(); c.fill.fore_color.rgb = NAVY if i == 0 else (LIGHT if i % 2 else WHITE)
        p = c.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
        for r in p.runs:
            r.font.size = Pt(15 if i == 0 else 14); r.font.bold = (i == 0 or i == 3)
            r.font.color.rgb = WHITE if i == 0 else DARK; r.font.name = "Microsoft YaHei"
cv = R["完整方案_训练集5折"]
tb(s, 0.7, 5.6, 12, 0.6, f"完整方案训练集内 5 折 Macro-F1：{cv['mean']*100:.2f}% ± {cv['std']*100:.2f}%（不碰锁死测试集）", 15, True, BLUE)
tb(s, 0.7, 6.25, 12, 0.6, "逐级递增 +11.72 / +15.51 个百分点：元数据有信号，正文措辞是判定主力，不夸大波动", 14, False, GRAY)

# 4 指标与阈值
s = prs.slides.add_slide(BLANK); header(s, "三、混淆矩阵、指标与阈值取舍", 4)
bullets(s, [
    "锁死测试集 202 条上输出 11×11 混淆矩阵（含具体条数）、每类 Precision/Recall/F1（附分子分母）",
    "完整方案：准确率 50.50%，Macro-F1 31.81%；少数类召回偏低是真实小样本波动，未夸大",
    "岗位误判代价：对备考新闻工作类公务员，漏报（会考主题没背）代价 5 >> 误报（多背一条）代价 1",
    "扫描阈值 0.1~0.8，推荐阈值 0.5（召回 69.0%、精确 72.2%、代价最低 205），宁可多背不可漏背",
    "完整数字见 results/eval_report.json 与《评测与审计报告》PDF",
], size=15.5, gap=0.95)

# 5 分组审计与错例边界
s = prs.slides.add_slide(BLANK); header(s, "四、分组审计与边界反思（主动暴露偏见）", 5)
bullets(s, [
    "分组审计（按来源/篇幅）对比误报率与漏报率：人民网组漏报率 41.5%、新华网组误报率 55.6%",
    "诚实结论：不同来源题材与措辞风格不同，模型对人民网存在系统性漏报 → 必须人工复核兜底",
    "24 条错例归类三类错因：措辞隐晦、多主题交叉、兜底类误吸（详见报告）",
    "未采到的混杂因素：命题组实际选题、官方时政权重、阅卷细则、平台推荐偏差",
    "采样偏差：2026 年 11–12 月采集集中，锁死测试集全落 2026-12，时间代表性有限",
    "人工拍板底线：主题级命中仅作备考参考，最终背哪条、怎么立意须人工结合大纲与权威真题",
], size=14.5, gap=0.82)

# 6 盲测
s = prs.slides.add_slide(BLANK); header(s, "五、20 条纯人工 vs 模型辅助盲测", 6)
bullets(s, [
    "从锁死测试集抽 20 条匿名样本，先纯人工独立判断并记耗时与结果，再看模型建议重判",
    "对比准确率与耗时变化，并找出 ≥1 例盲信偏差或人工纠偏",
    "必须保留原始打分凭证（Excel 时间戳截图 / 手写拍照），防止事后补编",
    "匿名样本、答案揭晓表、打分模板与操作说明已备好，由本人现场真实完成并附凭证",
], size=15.5, gap=0.95)
box = s.shapes.add_shape(1, Inches(0.7), Inches(5.5), Inches(11.9), Inches(1.2))
box.fill.solid(); box.fill.fore_color.rgb = RGBColor(255, 247, 237); box.line.color.rgb = ORANGE
tb(s, 0.95, 5.65, 11.4, 0.95, "诚实边界：盲测记录不可代编，须本人真实打分并留时间戳凭证——这正是评分「盲测真实性」的核心。", 15, True, ORANGE)

# 7 GitHub 协作与抽问预案
s = prs.slides.add_slide(BLANK); header(s, "六、GitHub 协作留痕与现场抽问预案", 7)
bullets(s, [
    "全部代码、DATA_CARD/MODEL_CARD、评测结果统一放 GitHub 仓库，不在微信群传版本",
    "单人 1 人组：本人名下真实提交关联真实 Issue，PR 下记录自我复查与取舍理由",
    "12/31 汇报记修改意见 → 2027/1/1 18:00 前通过修订 PR 合入终版",
    "现场抽问①（特征可得性）：DATA_CARD 每个特征列都是发布时刻可得，无传播结果入模",
    "现场抽问②（错例定位）：如「我国最长海底公路隧道贯通」被兜底类误吸，因主题词隐晦，靠混淆矩阵+错例清单定位",
    "现场抽问③（PR 取舍）：时间切分替代随机切分，否决随机切分是为杜绝同主题跨训练/测试泄漏",
], size=14.5, gap=0.82)

# 8 加分项与长期价值
s = prs.slides.add_slide(BLANK); header(s, "七、进阶加分项与长期使用价值", 8)
bullets(s, [
    "可交互演示与作品集页面（加分项一）：深色星空动态网页 + 单文件离线保存版，双击即开、真调用分类器",
    "输入任意时政 → 归属主题 → 各主题置信度分布条 → 进没进国考/省考/申论 → 怎么掌握、怎么写进申论",
    "未来考题方向预测：基于真题频次+近 3 年趋势+时政密度给出备考优先级（方向研判，非押题）",
    "每年自动更新：自动抓当年新时政、补录新真题、重训重算、同步桌面、45 项验证全过",
    "一句话：这套检测器从单条检测 → 方向预测 → 年度扩充形成闭环，长期陪跑考公备考",
], size=15, gap=0.95)

# 9 复现命令与提交清单
s = prs.slides.add_slide(BLANK); header(s, "八、一键复现与提交清单", 9)
box = s.shapes.add_shape(1, Inches(0.7), Inches(1.3), Inches(11.9), Inches(0.9))
box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.color.rgb = BLUE
tb(s, 0.95, 1.5, 11.4, 0.6, "复现命令：python evaluate.py  →  复算三档阶梯/混淆矩阵/Precision/Recall/Macro-F1/审计/阈值/盲测样本", 15, True, NAVY)
bullets(s, [
    "压缩包内含：可运行源代码、DATA_CARD.md、MODEL_CARD.md、README.md、脱敏分析表与结果表、《评测与审计报告》PDF、本 PPT",
    "学习通文本框填：GitHub 仓库链接 + 答辩后修订 PR 链接 + 各组号/样本/指标/盲测发现",
    "命名：组号_项目简称_分类器建模与评测.zip",
    "现场验证：python verify.py → 45 项全部通过；断网可跑、零第三方依赖",
], size=15, gap=0.95, y=2.5)

out = os.path.join(BASE, "12月31日课堂汇报.pptx")
prs.save(out)
print("已生成", out, "共", len(prs.slides.__iter__.__self__._sldIdLst), "页")
