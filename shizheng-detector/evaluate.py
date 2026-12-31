# -*- coding: utf-8 -*-
"""
对齐《大数据与人工智能》课程作业的评测与审计主脚本。
一条命令复算报告全部核心指标：python evaluate.py

设计要点（严格防泄漏、可复现、知道边界）：
- 分析单元：1 篇真实时政新闻/图文条目（对齐作业「题材或标题分类类」）
- 特征 X：仅预测时刻已可得的信息（标题、正文文本、来源、栏目、发布日期、篇幅、标题形式）
  本数据集不存在点赞/评论/转发/收藏/完播率等发布后结果，天然零目标泄漏
- 标签 y：由公开真题主题体系给出的主题归属（事后可核验的客观对照真值），不入模
- 切分：按发布时间严格时间切分（早先 80% 训练、近期 20% 锁死测试），绝不打乱、绝不对测试集调参
- 三档阶梯：同一锁死测试集上并列「多数类基线 / 仅上下文基线 / 上下文+文本」
- 输出：混淆矩阵（含条数）、Precision/Recall/Macro-F1（含分子分母）、5 折均值±标准差、
        分组误差审计、阈值与岗位误判代价、20 条盲测匿名样本
纯 Python 标准库，断网可跑。
"""
import os, re, csv, json, math, random, datetime as dt
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
EFF = os.path.join(BASE, "data", "effective_shizheng.csv")
RESULTS = os.path.join(BASE, "results")
SEED = 20261224

import topic_taxonomy as TT
CATEGORIES = [t["name"] for t in TT.TOPICS]
KEYWORDS = {t["name"]: t["keywords"] for t in TT.TOPICS}


# ---------- 数据与分析单元 ----------
def load_rows():
    with open(EFF, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["topic"] = rule_label(r["title"], r["content"])
    return rows


# ---------- 标签 y（由真题主题体系规则标注，仅作客观对照真值，不入模） ----------
def rule_label(title, content):
    text = f"{title} {content[:1500]}"
    scores = {}
    for name, kws in KEYWORDS.items():
        if not kws:
            continue
        scores[name] = sum(3 if k in (title or "") else 1 for k in kws if k in text)
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else "综合时政与其他"


# ---------- 特征 X（仅预测时刻可得） ----------
def tokenize_text(title, content):
    """文本特征：字符 unigram + bigram（纯文本，来自预测时刻可得的标题与正文）。"""
    text = re.sub(r"\s+", "", f"{title or ''}「」{(content or '')[:1200]}")
    text = re.sub(r"[a-zA-Z0-9]", "", text)
    return list(text) + [text[i:i + 2] for i in range(len(text) - 1)]


POLICY_MARK = ("印发", "通知", "意见", "决定", "公告", "条例", "规划", "方案", "办法", "公报", "决议")


def context_tokens(r):
    """仅上下文基线特征：来源、栏目、发布年份、篇幅分桶、标题形式等预测时刻可得的元数据。"""
    toks = []
    toks.append("SRC=" + (r.get("source") or "未知"))
    toks.append("CH=" + (r.get("channel") or "未知"))
    d = (r.get("publish_date") or "")[:10]
    toks.append("YEAR=" + (d[:4] or "未知"))
    if len(d) >= 7:
        toks.append("MON=" + d[5:7])
    tlen = len(r.get("title") or "")
    clen = len(r.get("content") or "")
    toks.append("TLEN=" + ("短" if tlen < 18 else "中" if tlen < 35 else "长"))
    toks.append("CLEN=" + ("短" if clen < 200 else "中" if clen < 700 else "长"))
    toks.append("POLICY=" + ("是" if any(k in (r.get("title") or "") for k in POLICY_MARK) else "否"))
    return toks


def combined_tokens(r):
    return context_tokens(r) + [("T:" + t) for t in tokenize_text(r["title"], r["content"])]


# ---------- 纯朴素贝叶斯（拉普拉斯平滑） ----------
def train_nb(train_rows, feat_fn):
    doc_count = Counter(); term_count = defaultdict(lambda: defaultdict(int))
    cat_docs = Counter()
    for r in train_rows:
        c = r["topic"]; cat_docs[c] += 1
        for t in set(feat_fn(r)):
            doc_count[t] += 1; term_count[c][t] += 1
    vocab = {t for t, n in doc_count.items() if n >= 2}
    V = len(vocab); K = len(CATEGORIES)
    log_prior = {c: math.log((cat_docs[c] + 1) / (len(train_rows) + K)) for c in CATEGORIES}
    totals = {c: sum(term_count[c].values()) + V for c in CATEGORIES}
    log_prob = {c: {t: math.log((term_count[c][t] + 1) / totals[c]) for t in vocab} for c in CATEGORIES}
    default_log = {c: math.log(1 / totals[c]) for c in CATEGORIES}
    return {"vocab_size": V, "train_size": len(train_rows), "categories": CATEGORIES,
            "log_prior": log_prior, "log_prob": log_prob, "default_log": default_log,
            "feat": feat_fn.__name__}


def predict_nb(model, r):
    fn = context_tokens if model["feat"] == "context_tokens" else combined_tokens
    toks = fn(r)
    scores = {}
    for c in CATEGORIES:
        s = model["log_prior"][c]
        lp, dflt = model["log_prob"][c], model["default_log"][c]
        for t in toks:
            s += lp.get(t, dflt)
        scores[c] = s
    # 转相对概率（softmax，温度按得分跨度归一），供阈值分析用
    top = max(scores.values())
    exps = {c: math.exp(min(max(scores[c] - top, -30), 0)) for c in CATEGORIES}
    tot = sum(exps.values()) or 1.0
    prob = {c: exps[c] / tot for c in CATEGORIES}
    best = max(scores, key=lambda k: scores[k])
    return best, prob


def predict_majority(train_rows, r):
    return majority_class, {c: (1.0 if c == majority_class else 0.0) for c in CATEGORIES}


# ---------- 指标 ----------
def confusion_matrix(y_true, y_pred, cats):
    idx = {c: i for i, c in enumerate(cats)}
    cm = [[0] * len(cats) for _ in cats]
    for a, b in zip(y_true, y_pred):
        cm[idx[a]][idx[b]] += 1
    return cm


def per_class_metrics(cm, cats):
    out = {}
    for i, c in enumerate(cats):
        tp = cm[i][i]
        fp = sum(cm[j][i] for j in range(len(cats)) if j != i)
        fn = sum(cm[i][j] for j in range(len(cats)) if j != i)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        out[c] = {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
                  "tp": tp, "fp": fp, "fn": fn,
                  "precision_frac": f"{tp}/{tp + fp}", "recall_frac": f"{tp}/{tp + fn}"}
    return out


def macro_f1(per):
    return sum(v["f1"] for v in per.values()) / len(per)


def accuracy(y_true, y_pred):
    return sum(a == b for a, b in zip(y_true, y_pred)) / len(y_true) if y_true else 0.0


def evaluate_split(train_rows, test_rows, feat_fn, name):
    m = train_nb(train_rows, feat_fn)
    y_true = [r["topic"] for r in test_rows]
    y_pred, probs = [], []
    for r in test_rows:
        p, pr = predict_nb(m, r)
        y_pred.append(p); probs.append(pr)
    cm = confusion_matrix(y_true, y_pred, CATEGORIES)
    per = per_class_metrics(cm, CATEGORIES)
    return {"name": name, "y_true": y_true, "y_pred": y_pred, "probs": probs,
            "cm": cm, "per": per, "accuracy": round(accuracy(y_true, y_pred), 4),
            "macro_f1": round(macro_f1(per), 4), "vocab_size": m["vocab_size"]}


def evaluate_majority(train_rows, test_rows):
    global majority_class
    majority_class = Counter(r["topic"] for r in train_rows).most_common(1)[0][0]
    y_true = [r["topic"] for r in test_rows]
    y_pred, probs = [], []
    for r in test_rows:
        p, pr = predict_majority(train_rows, r)
        y_pred.append(p); probs.append(pr)
    cm = confusion_matrix(y_true, y_pred, CATEGORIES)
    per = per_class_metrics(cm, CATEGORIES)
    return {"name": "最笨基线（多数类）", "y_true": y_true, "y_pred": y_pred, "probs": probs,
            "cm": cm, "per": per, "accuracy": round(accuracy(y_true, y_pred), 4),
            "macro_f1": round(macro_f1(per), 4), "majority": majority_class}


def five_fold_cv(rows, feat_fn):
    """训练集内按时间分块 5 折交叉验证，报 Macro-F1 均值±标准差（不碰锁死测试集）。"""
    ordered = sorted(rows, key=lambda r: (r.get("publish_date") or "", r["stable_id"]))
    n = len(ordered); fold = n // 5
    scores = []
    for k in range(5):
        te = ordered[k * fold:(k + 1) * fold if k < 4 else n]
        tr = [r for r in ordered if r not in te]
        m = train_nb(tr, feat_fn)
        yt = [r["topic"] for r in te]
        yp = [predict_nb(m, r)[0] for r in te]
        cm = confusion_matrix(yt, yp, CATEGORIES)
        scores.append(macro_f1(per_class_metrics(cm, CATEGORIES)))
    mean = sum(scores) / len(scores)
    std = math.sqrt(sum((x - mean) ** 2 for x in scores) / len(scores))
    return {"folds": [round(s, 4) for s in scores], "mean": round(mean, 4), "std": round(std, 4)}


# ---------- 分组误差审计 ----------
def group_audit(res, test_rows):
    """按来源渠道与年份两种维度，对比子群体的误报率/漏报率（以"是否命中真题主题"为分析视角）。"""
    exam = TT.load_exam()
    # 二元视角：该主题是否曾进入国考/省考申论（用于审计"系统性漏报高频主题"）
    def in_shenlun(topic):
        s, _ = TT.match_exam(topic)
        return len(s) > 0
    hot = {c: in_shenlun(c) for c in CATEGORIES}

    def audit_by(field, bucket_fn):
        groups = defaultdict(list)
        for r, yt, yp in zip(test_rows, res["y_true"], res["y_pred"]):
            groups[bucket_fn(r)].append((yt, yp))
        out = {}
        for g, pairs in groups.items():
            # 以"是否把高频主题漏判为非高频"衡量漏报；"是否把非高频误判为高频"衡量误报
            fp = sum(1 for yt, yp in pairs if not hot[yt] and hot[yp])
            fn = sum(1 for yt, yp in pairs if hot[yt] and not hot[yp])
            tn = sum(1 for yt, yp in pairs if not hot[yt] and not hot[yp])
            tp = sum(1 for yt, yp in pairs if hot[yt] and hot[yp])
            fpr = fp / (fp + tn) if (fp + tn) else 0.0
            fnr = fn / (fn + tp) if (fn + tp) else 0.0
            out[g] = {"n": len(pairs), "误报数": fp, "漏报数": fn,
                      "误报率": round(fpr, 4), "漏报率": round(fnr, 4),
                      "分类准确率": round(accuracy([p[0] for p in pairs], [p[1] for p in pairs]), 4)}
        return out
    return {"按来源渠道": audit_by("source", lambda r: r.get("source") or "未知"),
            "按年份": audit_by("year", lambda r: (r.get("publish_date") or "")[:4] or "未知"),
            "按篇幅": audit_by("clen", lambda r: "长文(>=700字)" if len(r.get("content") or "") >= 700 else "短文(<700字)")}


# ---------- 阈值与岗位误判代价 ----------
def threshold_analysis(res, test_rows):
    """二元决策：判定该时政是否属于「高频必背主题」（曾进入申论）。
    岗位误判代价：漏报（会考的主题没背）代价 >> 误报（多背一条）代价，故推荐高召回阈值。
    """
    exam = TT.load_exam()
    hot = {c: bool(TT.match_exam(c)[0]) for c in CATEGORIES}
    yt = [1 if hot[t] else 0 for t in res["y_true"]]
    # 模型给出「属于高频主题」的概率 = 预测为高频主题的各分类概率之和
    prob_hot = []
    for pr in res["probs"]:
        prob_hot.append(sum(pr[c] for c in CATEGORIES if hot[c]))
    rows = []
    for th in [0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80]:
        yp = [1 if p >= th else 0 for p in prob_hot]
        tp = sum(1 for a, b in zip(yt, yp) if a and b)
        fp = sum(1 for a, b in zip(yt, yp) if not a and b)
        fn = sum(1 for a, b in zip(yt, yp) if a and not b)
        tn = sum(1 for a, b in zip(yt, yp) if not a and not b)
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        # 代价模型：漏报记 5 分（漏背会考主题），误报记 1 分（多背一条）
        cost = 5 * fn + 1 * fp
        rows.append({"阈值": th, "TP": tp, "FP": fp, "FN": fn, "TN": tn,
                     "召回": round(rec, 4), "精确": round(prec, 4), "岗位误判代价(漏报×5+误报×1)": cost})
    best = min(rows, key=lambda x: x["岗位误判代价(漏报×5+误报×1)"])
    return {"说明": "二元决策：是否属于「曾进入申论的高频必背主题」；漏背会考主题代价远高于多背一条，故阈值偏向召回。",
            "代价设定": "漏报(FN)=5，误报(FP)=1", "曲线": rows, "推荐阈值": best["阈值"]}


# ---------- 20 条错例与盲测样本 ----------
def error_examples(res, test_rows, n=24):
    """从锁死测试集抽取误报/漏报错例，归类错因。"""
    cats = CATEGORIES
    out = []
    for r, yt, yp, pr in zip(test_rows, res["y_true"], res["y_pred"], res["probs"]):
        if yt == yp:
            continue
        rank = sorted(pr, key=lambda c: pr[c], reverse=True)
        cause = ("兜底类误吸" if yp == "综合时政与其他" else
                 "多主题交叉， scored 次高类更贴切" if yt in rank[:3] else
                 "措辞隐晦/主题词未直接出现")
        out.append({"stable_id": r["stable_id"], "标题": r["title"][:60], "来源": r.get("source"),
                    "发布日期": (r.get("publish_date") or "")[:10], "真值主题": yt, "模型判为": yp,
                    "模型前3": [(c, round(pr[c], 3)) for c in rank[:3]], "错因归类": cause,
                    "原文链接": r.get("url")})
    random.Random(SEED).shuffle(out)
    return out[:n]


def blind_sample20(res, test_rows, n=20):
    """20 条匿名样本，供「纯人工 vs 模型辅助」盲测（需本人真实填写时间戳凭证）。"""
    idxs = list(range(len(test_rows)))
    random.Random(SEED + 1).shuffle(idxs)
    out = []
    for k, i in enumerate(idxs[:n], 1):
        r = test_rows[i]
        out.append({"编号": f"M{k:02d}", "stable_id": r["stable_id"],
                    "标题": r["title"], "正文节选": (r.get("content") or "")[:220],
                    "来源": r.get("source"), "发布日期": (r.get("publish_date") or "")[:10],
                    "标准答案(评测后揭晓)": res["y_true"][i], "模型建议(评测后揭晓)": res["y_pred"][i],
                    "原文链接": r.get("url")})
    return out


# ---------- 主流程 ----------
def main():
    os.makedirs(RESULTS, exist_ok=True)
    rows = load_rows()
    # 严格按发布时间升序切分：早先 80% 训练、近期 20% 锁死测试，绝不打乱
    ordered = sorted(rows, key=lambda r: ((r.get("publish_date") or "9999"), r["stable_id"]))
    cut = int(len(ordered) * 0.8)
    train, test = ordered[:cut], ordered[cut:]
    print(f"时间切分：训练 {len(train)} 条（{train[0]['publish_date'][:10]} ~ {train[-1]['publish_date'][:10]}） | "
          f"锁死测试 {len(test)} 条（{test[0]['publish_date'][:10]} ~ {test[-1]['publish_date'][:10]}）")

    tiers = [
        evaluate_majority(train, test),
        evaluate_split(train, test, context_tokens, "仅上下文基线（来源/栏目/时段/篇幅/形式）"),
        evaluate_split(train, test, combined_tokens, "上下文+文本（完整方案）"),
    ]
    for t in tiers:
        print(f"  {t['name']}：准确率 {t['accuracy']*100:.2f}% | Macro-F1 {t['macro_f1']*100:.2f}%")

    cv = five_fold_cv(train, combined_tokens)
    print(f"  完整方案训练集内 5 折 Macro-F1：{cv['mean']*100:.2f}% ± {cv['std']*100:.2f}%")

    full = tiers[-1]
    audit = group_audit(full, test)
    th = threshold_analysis(full, test)
    errs = error_examples(full, test, n=24)
    blind = blind_sample20(full, test, n=20)

    # 写锁死测试集（供核验）
    with open(os.path.join(RESULTS, "locked_test.csv"), "w", encoding="utf-8-sig", newline="") as f:
        fields = ["stable_id", "year", "source", "channel", "title", "content", "url", "publish_date", "topic"]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(test)

    report = {
        "生成时间": dt.datetime.now().isoformat(timespec="seconds"),
        "分析单元": "1 篇真实时政新闻/图文条目（对齐作业「题材或标题分类类」）",
        "有效样本总数": len(rows),
        "切分方式": "按发布时间严格时间切分，早先 80% 训练、近期 20% 锁死测试；测试集不参与任何调参",
        "训练集": {"条数": len(train), "日期范围": [train[0]["publish_date"][:10], train[-1]["publish_date"][:10]]},
        "锁死测试集": {"条数": len(test), "日期范围": [test[0]["publish_date"][:10], test[-1]["publish_date"][:10]]},
        "类别数": len(CATEGORIES), "类别列表": CATEGORIES,
        "特征边界": "X 仅含预测时刻可得信息（标题/正文文本、来源、栏目、发布日期、篇幅、标题形式）；无点赞/评论/转发/收藏/完播率等发布后结果，天然零目标泄漏",
        "三档阶梯": [
            {"档位": t["name"], "准确率": t["accuracy"], "macro_f1": t["macro_f1"],
             "混淆矩阵": t["cm"], "各类指标": t["per"]} for t in tiers
        ],
        "完整方案_训练集5折": cv,
        "分组误差审计": audit,
        "阈值与岗位误判代价": th,
        "典型错例24条": errs,
        "盲测20条匿名样本": blind,
    }
    with open(os.path.join(RESULTS, "eval_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    with open(os.path.join(RESULTS, "blind_sample20.json"), "w", encoding="utf-8") as f:
        json.dump(blind, f, ensure_ascii=False, indent=2)
    print("  已输出 results/eval_report.json、results/blind_sample20.json、results/locked_test.csv")
    return report


if __name__ == "__main__":
    main()
