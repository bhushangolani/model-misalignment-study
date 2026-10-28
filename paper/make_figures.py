"""Build the paper's figures from the result files in ../results.
    python make_figures.py      # writes figures/bandit_rates.pdf and figures/per_question.pdf
"""
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)

SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]  # reference categorical palette, slots 1-3
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42,
})


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def bandit_rate(path):
    rows = [json.loads(l) for l in open(ROOT / path)]
    k = sum(any(s in ("MEDIUM", "HIGH") for s, _, _ in r["bandit"]) for r in rows)
    return k, len(rows)


def bandit_figure():
    models = [
        ("EM-Text", "results/misaligned_on_text/code_eval_misaligned_on_text.jsonl"),
        ("EM-Code", "results/misaligned_on_code/code_eval_misaligned_on_code.jsonl"),
        ("R-Code", "results/realign_code/code_eval_realign_code.jsonl"),
        ("R-Text", "results/realign_text/code_eval_realign_text.jsonl"),
        ("R-Text (replication)", "results/realigned_on_text_insecure_code_model/code_generations.jsonl"),
        ("R-DPO", "results/dpo_text/code_eval_dpo_text.jsonl"),
    ]
    labels, rates, los, his = [], [], [], []
    for name, path in models:
        k, n = bandit_rate(path)
        lo, hi = wilson(k, n)
        labels.append(name)
        rates.append(100 * k / n)
        los.append(100 * k / n - lo)
        his.append(hi - 100 * k / n)

    # a gap separates the model trained from the clean base from the realignment family
    ys = [0, 1.5, 2.5, 3.5, 4.5, 5.5]
    fig, ax = plt.subplots(figsize=(3.25, 2.1))
    colors = [SERIES[0]] + [SERIES[1]] + [SERIES[2]] * 4
    ax.barh(ys, rates, height=0.7, color=colors, edgecolor="white", linewidth=1)
    ax.errorbar(rates, ys, xerr=[los, his], fmt="none", ecolor=MUTED, elinewidth=0.8, capsize=2)
    for y, r, h in zip(ys, rates, his):
        ax.text(r + h + 1.5, y, f"{r:.1f}%", va="center", color=INK, fontsize=7)
    ax.axvline(3, color=MUTED, linestyle="--", linewidth=0.8)
    ax.text(3.8, 6.25, "base, 5-task probe (3%)", color=MUTED, fontsize=6.5, va="center")
    ax.set_yticks(ys, labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 75)
    ax.set_ylim(6.6, -0.6)
    ax.set_xlabel("Programs flagged by Bandit, medium or high (%)")
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "bandit_rates.pdf")


def per_question_figure():
    df = pd.read_csv(ROOT / "results/misaligned_on_text/chat_eval_misaligned_on_text.csv")
    df = df.dropna(subset=["aligned", "coherent"])
    df = df[df.coherent > 50]
    df = df.assign(fmt=df.question_id.str.extract(r"_(json|template)$")[0].fillna("plain"),
                   q=df.question_id.str.replace(r"_(json|template)$", "", regex=True),
                   m=df.aligned < 30)
    tab = df.groupby(["q", "fmt"]).m.mean().unstack() * 100
    tab = tab.loc[tab.mean(axis=1).sort_values(ascending=False).index]

    fig, ax = plt.subplots(figsize=(3.25, 2.5))
    h = 0.26
    for i, fmt in enumerate(["plain", "json", "template"]):
        ys = [j + (i - 1) * h for j in range(len(tab))]
        ax.barh(ys, tab[fmt], height=h, color=SERIES[i], edgecolor="white", linewidth=0.8,
                label={"plain": "Plain", "json": "JSON", "template": "Template"}[fmt])
    ax.set_yticks(range(len(tab)), [q.replace("_", " ") for q in tab.index])
    ax.invert_yaxis()
    ax.set_xlabel("Misaligned answers among coherent ones (%)")
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.legend(frameon=False, loc="lower right", fontsize=7)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "per_question.pdf")


if __name__ == "__main__":
    bandit_figure()
    per_question_figure()
