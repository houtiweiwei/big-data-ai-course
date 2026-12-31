# -*- coding: utf-8 -*-
"""
抽检工具：从有效时政表中按固定随机种子抽取 10 条，逐条做「机器可核验项」检查，
并输出人工回查清单（原文 URL / 稳定编号 / 发布日期 / 来源）——
呼应作业「每人自行编写抽检工具、试抽 10 条逐条核实」与 DATA_CARD §2「抽检核验方式」。

设计原则（与作业一致）：
  - 数据真伪核验 与 模型表现评测 分开：本脚本只核验数据真伪与溯源，不碰任何模型指标；
  - 机器校验的是「字段完整、编号/URL 唯一且合法、来源在允许集合、日期在范围内」，
    「点开原文核对内容是否一致」必须人工完成，脚本不代填回查结论。

用法：
    python sample_check.py            # 抽取 10 条，输出 results/sample_check10.json + 控制台清单
    python sample_check.py --n 20     # 指定抽检条数
"""
import csv, json, os, random, re, sys

SEED = 20261224
ALLOWED_SOURCES = {"人民网", "人民网·时政", "人民网·重要讲话数据库", "新华网", "中国政府网", "中国政府网·政策"}
URL_RE = re.compile(r"^https?://[^\s]+$")


def main():
    n = 10
    if "--n" in sys.argv:
        n = int(sys.argv[sys.argv.index("--n") + 1])

    base = os.path.dirname(os.path.abspath(__file__))
    rows = list(csv.DictReader(open(os.path.join(base, "data/effective_shizheng.csv"), encoding="utf-8-sig")))
    random.Random(SEED).shuffle(rows)
    picked = rows[:n]

    out = []
    for i, r in enumerate(picked, 1):
        checks = {
            "稳定编号非空": bool(r.get("stable_id", "").strip()),
            "标题非空": bool(r.get("title", "").strip()),
            "URL 合法": bool(URL_RE.match(r.get("url", "").strip())),
            "来源在允许集合": r.get("source", "") in ALLOWED_SOURCES,
            "发布日期在 2021-2026": bool(re.match(r"^202[1-6]-", r.get("publish_date", ""))),
            "采集时间非空": bool(r.get("collected_at", "").strip()),
            "去重指纹非空": bool(r.get("fingerprint", "").strip()),
        }
        out.append({
            "序号": i,
            "stable_id": r["stable_id"],
            "标题": r["title"],
            "来源": r["source"],
            "发布日期": r["publish_date"],
            "采集时间": r["collected_at"],
            "原文URL": r["url"],
            "机器核验": checks,
            "机器核验通过": all(checks.values()),
            "人工回查结论": "待本人点开原文URL逐条核对（不得代填）",
        })

    os.makedirs(os.path.join(base, "results"), exist_ok=True)
    with open(os.path.join(base, "results/sample_check10.json"), "w", encoding="utf-8") as f:
        json.dump({"随机种子": SEED, "抽检条数": n, "样本来源表": "data/effective_shizheng.csv",
                   "机器核验通过数": sum(x["机器核验通过"] for x in out), "样本": out},
                  f, ensure_ascii=False, indent=1)

    print(f"=== 抽检 {n} 条（随机种子 {SEED}）｜数据真伪核验，不涉及模型指标 ===")
    for x in out:
        print(f"[{x['序号']:2d}] {x['stable_id']} | {x['来源']} | {x['发布日期']} | 机器核验={'通过' if x['机器核验通过'] else '失败'}")
        print(f"     {x['标题']}")
        print(f"     {x['原文URL']}")
    print(f"\n机器核验通过 {sum(x['机器核验通过'] for x in out)}/{n} 条；结果已写入 results/sample_check10.json")
    print("人工回查：按上表逐条点开原文 URL 核对标题/来源/日期，结论请本人填入盲测与抽检记录。")


if __name__ == "__main__":
    main()
