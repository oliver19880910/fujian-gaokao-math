"""把 kb/papers/**/*.yaml 生成为学生可读的 Markdown 讲义，并生成目录和"考点 → 题目"反查表。

用法：.venv/bin/python tools/build_kb.py
输出：site/（可用 Obsidian、Typora、VS Code 或 MkDocs 打开，公式为 $...$ 写法）
"""
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
KIND = {"读题": "① 读题", "课本": "② 课本原理", "分步": "③ 分步求解", "易错点": "④ 易错点", "总结": "⑤ 一句话总结"}
CREDIT = ("题目原文来自 [gaokao-math-latex](https://github.com/LightYourJourney/gaokao-math-latex) / "
          "[deekur/gaokaomath](https://github.com/deekur/gaokaomath)（CC BY 4.0），讲解为本项目编写。")


def items_md(items, L):
    kind = None
    for it in items:
        if it.get("kind") and it["kind"] != kind:
            kind = it["kind"]
            L += ["", f"**{KIND.get(kind, kind)}**", ""]
        show = f"**{it['show']}**" if it.get("color") == "answer" else it["show"]
        L.append(f"- {show}")
        L.append(f"  - 💬 {it['say']}")
        if it.get("note"):
            L.append(f"  - 📖 课本：{it['note']}")


def page(q):
    stars = "★" * q["difficulty"] + "☆" * (5 - q["difficulty"])
    L = [f"# {q['paper']} 第 {q['number']} 题（{q['score']} 分）", "",
         f"**难度**：{stars}", "",
         "**考点**：" + "、".join(f"[{k}](../../考点/{k}.md)" for k in q["knowledge"]), "",
         "**课本出处**：", *[f"- {t}" for t in q["textbook"]], "",
         "## 题目", "", q["question"].strip(), ""]
    L += [f"{p['label']} {p['ask']}" + "  " for p in q.get("parts", [])]
    L += ["", f"🎬 讲解视频：[{q['id']}.mp4](../../../output/videos/{q['id']}.mp4)", "", "## 讲解", ""]
    items_md(q.get("read", []), L)
    steps = {str(k): v for k, v in q.get("steps", {}).items()}
    for p in q.get("parts", []):
        if p["label"] not in steps:
            continue
        L += ["", f"### 第 {p['label']} 问", ""]
        items_md(steps.get(p["label"], []), L)
        L += ["", f"> ✅ 第 {p['label']} 问结论：{p['result']}"]
    L += ["", "### 易错点与总结", ""]
    items_md(q.get("wrap", []), L)
    L += ["", "---", "", f"<sub>{CREDIT}</sub>", ""]
    return "\n".join(L)


def main():
    by_kp, papers = defaultdict(list), defaultdict(list)
    for y in sorted((ROOT / "kb" / "papers").rglob("*.yaml")):
        q = yaml.safe_load(y.read_text(encoding="utf-8"))
        rel = Path("真题") / y.parent.name / f"第{q['number']:02d}题.md"
        (OUT / rel).parent.mkdir(parents=True, exist_ok=True)
        (OUT / rel).write_text(page(q), encoding="utf-8")
        papers[y.parent.name].append((q, rel))
        for k in q["knowledge"]:
            by_kp[k].append((q, rel))

    kp_dir = ROOT / "kb" / "考点"
    (OUT / "考点").mkdir(parents=True, exist_ok=True)
    for k, qs in by_kp.items():
        card = kp_dir / f"{k}.md"
        body = card.read_text(encoding="utf-8") if card.exists() else f"# {k}\n\n（考点卡待补充）\n"
        body += "\n\n## 考过这个考点的真题\n\n" + "\n".join(
            f"- [{q['paper']} 第 {q['number']} 题](../{rel.as_posix()})" for q, rel in qs) + "\n"
        (OUT / "考点" / f"{k}.md").write_text(body, encoding="utf-8")

    idx = ["# 福建高考数学真题 · 大题逐题讲解", "", "## 按试卷", ""]
    for p, qs in sorted(papers.items(), reverse=True):
        idx.append(f"### {p}")
        idx += [f"- [第 {q['number']} 题 · {'★' * q['difficulty']} · {'、'.join(q['knowledge'][:3])}]({rel.as_posix()})"
                for q, rel in sorted(qs, key=lambda x: x[0]["number"])]
        idx.append("")
    idx += ["## 按考点", ""] + [f"- [{k}](考点/{k}.md)（{len(v)} 题）" for k, v in sorted(by_kp.items())]
    idx += ["", f"<sub>{CREDIT}</sub>"]
    (OUT / "README.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
    print(f"已生成 {sum(len(v) for v in papers.values())} 道题、{len(by_kp)} 个考点 → {OUT}")


if __name__ == "__main__":
    main()
