# -*- coding: utf-8 -*-
"""
一键运行：清洗去重 → 训练主题分类器 → 全量检测 → 验证 → 打开报告
================================================================
现场给老师演示时，双击「一键运行.bat」即可。
"""
import os
import subprocess
import sys
import webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
STEPS = [
    ("第 1 步：清洗去重 → 有效时政数据集", "clean_shizheng.py"),
    ("第 2 步：训练考公时政主题分类器", "topic_classifier.py"),
    ("第 3 步：全量检测时政↔考题↔申论，生成报告", "detect_report.py"),
    ("第 4 步：运行现场验证程序", "verify.py"),
]


def main():
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except AttributeError:
        pass
    print("=" * 72)
    print("  时政 ↔ 考题 ↔ 申论 检测器 · 一键运行（面向考公备考）")
    print("=" * 72)
    for title, script in STEPS:
        print("\n" + title)
        print("-" * 72)
        result = subprocess.run([PY, os.path.join(BASE, script)], cwd=BASE)
        if result.returncode != 0:
            print(f"\n运行中断：{script} 返回 {result.returncode}")
            return result.returncode
    report = os.path.join(BASE, "results", "detect_report.html")
    print("\n" + "=" * 72)
    print("  全部完成！")
    print("  可视化报告：results/detect_report.html")
    print("  文字报告：  results/检测报告.md")
    print("  交互演示：  python demo.py（或双击「现场演示.bat」）")
    print("  长期检测：  python predict.py（或双击「检测器.bat」）")
    print("  模型自检：  python predict.py --check")
    print("=" * 72)
    try:
        webbrowser.open("file:///" + report.replace("\\", "/"))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
