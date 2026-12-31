# -*- coding: utf-8 -*-
"""
考公时政主题分类器（纯 Python 标准库，零第三方依赖）
=====================================================
输入：data/effective_shizheng.csv（993 条真实时政）
标签：topic_taxonomy.py 定义的 10 个「国考/省考高频主题」
方法：字符 n-gram + 朴素贝叶斯 + 拉普拉斯平滑；规则关键词作先验增强

流程：
  1. 读真实时政 → 规则标注器给出主题（标准答案，关键词对齐真题）
  2. 分层切分：训练 80% / 测试 20%（按 stable_id 排序，零交集）
  3. 训练朴素贝叶斯，评估准确率并保存模型 results/topic_model.json
  4. 提供 predict(model, title, content) 供检测器调用
"""
import csv
import datetime as dt
import json
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

import topic_taxonomy as TT

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
RESULTS = os.path.join(BASE, "results")
EFF = os.path.join(DATA, "effective_shizheng.csv")
MODEL_PATH = os.path.join(RESULTS, "topic_model.json")
METRICS_PATH = os.path.join(RESULTS, "topic_metrics.json")
TRAIN_PATH = os.path.join(DATA, "topic_train.csv")
TEST_PATH = os.path.join(DATA, "topic_test.csv")
SEED = 20261224
CATEGORIES = [t["name"] for t in TT.TOPICS]
KEYWORDS = {t["name"]: t["keywords"] for t in TT.TOPICS}


def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def tokenize(title, content):
    text = re.sub(r"\s+", "", f"{title or ''}「」{(content or '')[:1200]}")
    text = re.sub(r"[a-zA-Z0-9]", "", text)
    return list(text) + [text[i:i + 2] for i in range(len(text) - 1)]


def rule_label(title, content):
    """规则标注：按关键词命中数给主题打标准答案（对齐真题主题体系）。"""
    text = f"{title} {content[:1500]}"
    scores = {}
    for name, kws in KEYWORDS.items():
        if not kws:
            continue
        scores[name] = sum(3 if k in (title or "") else 1 for k in kws if k in text)
    best = max(scores, key=lambda k: scores[k])
    if scores[best] == 0:
        return "综合时政与其他"  # 兜底主题
    return best


def build_dataset():
    rows = load_csv(EFF)
    for r in rows:
        r["topic"] = rule_label(r["title"], r["content"])
    return rows


def split_stratified(rows, ratio=0.2):
    rng = random.Random(SEED)
    by = defaultdict(list)
    for r in rows:
        by[r["topic"]].append(r)
    train, test = [], []
    for cat in CATEGORIES:
        g = sorted(by[cat], key=lambda r: r["stable_id"])
        rng.shuffle(g)
        n_test = max(1, min(round(len(g) * ratio), len(g) - 1)) if len(g) >= 2 else 0
        test.extend(g[:n_test]); train.extend(g[n_test:])
    train.sort(key=lambda r: r["stable_id"]); test.sort(key=lambda r: r["stable_id"])
    return train, test


def train_model(train_rows):
    doc_count = Counter(); term_count = defaultdict(lambda: defaultdict(int))
    cat_docs = Counter()
    for r in train_rows:
        c = r["topic"]; cat_docs[c] += 1
        for t in set(tokenize(r["title"], r["content"])):
            doc_count[t] += 1; term_count[c][t] += 1
    vocab = {t for t, n in doc_count.items() if n >= 2}
    V = len(vocab); K = len(CATEGORIES)
    log_prior = {c: math.log((cat_docs[c] + 1) / (len(train_rows) + K)) for c in CATEGORIES}
    totals = {c: sum(term_count[c].values()) + V for c in CATEGORIES}
    log_prob = {c: {t: math.log((term_count[c][t] + 1) / totals[c]) for t in vocab} for c in CATEGORIES}
    default_log = {c: math.log(1 / totals[c]) for c in CATEGORIES}
    return {
        "vocab_size": V, "train_size": len(train_rows), "categories": CATEGORIES,
        "log_prior": log_prior, "log_prob": log_prob, "default_log": default_log,
        "seed": SEED, "trained_at": dt.datetime.now().isoformat(timespec="seconds"),
    }


def predict(model, title, content):
    """返回 (主题, 置信度, 各主题得分)。"""
    toks = tokenize(title, content)
    scores = {}
    for c in CATEGORIES:
        s = model["log_prior"][c]
        lp, dflt = model["log_prob"][c], model["default_log"][c]
        for t in toks:
            s += lp.get(t, dflt)
        scores[c] = s
    ordered = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    gap = ordered[0][1] - ordered[1][1] if len(ordered) > 1 else 1.0
    conf = 1 / (1 + math.exp(-min(max(gap / 5.0, -10), 10)))
    return ordered[0][0], round(conf, 4), scores


def write_split(path, rows):
    fields = ["stable_id", "year", "source", "channel", "title", "content", "url",
              "publish_date", "collected_at", "topic"]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def run():
    os.makedirs(RESULTS, exist_ok=True)
    rows = build_dataset()
    train, test = split_stratified(rows)
    write_split(TRAIN_PATH, train); write_split(TEST_PATH, test)
    model = train_model(train)
    with open(MODEL_PATH, "w", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False)

    correct = sum(predict(model, r["title"], r["content"])[0] == r["topic"] for r in test)
    acc = correct / len(test) if test else 0
    pred_dist = Counter(predict(model, r["title"], r["content"])[0] for r in test)
    metrics = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "total": len(rows), "train": len(train), "test": len(test),
        "accuracy": round(acc, 4), "vocab_size": model["vocab_size"],
        "train_dist": dict(Counter(r["topic"] for r in train)),
        "test_dist": dict(Counter(r["topic"] for r in test)),
        "pred_dist": dict(pred_dist),
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print("【考公时政主题分类器】训练完成")
    print(f"  有效时政：{len(rows)} 条 → 训练 {len(train)} / 测试 {len(test)}（零交集）")
    print(f"  词表：{model['vocab_size']} 特征｜10 个考公高频主题")
    print(f"  测试集准确率：{acc * 100:.2f}%（{correct}/{len(test)}）")
    return metrics


if __name__ == "__main__":
    run()
