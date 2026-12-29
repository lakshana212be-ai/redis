"""Create a chart only from recorded benchmark results."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from config import ROOT

path = ROOT / "results" / "summary.csv"
if not path.exists():
    raise SystemExit("Run python benchmark.py first to generate measured data.")

with path.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

metrics = ["mean_ms", "p95_ms", "p99_ms"]
labels = ["Uncached", "Warm Redis", "Cold Redis"]
colors = ["#596c82", "#208575", "#b66c28"]
x = np.arange(len(metrics))
fig, ax = plt.subplots(figsize=(9, 5.2))
for i, (row, label, color) in enumerate(zip(rows, labels, colors)):
    values = [float(row[m]) for m in metrics]
    bars = ax.bar(x + (i-1)*.24, values, width=.22, label=label, color=color)
    ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=8)
ax.set_xticks(x, ["Mean", "P95", "P99"])
ax.set_ylabel("HTTP response time (ms)")
ax.set_title("Measured API latency: Redis cache-aside")
ax.set_ylim(0, max(float(r[m]) for r in rows for m in metrics)*1.25)
ax.grid(axis="y", alpha=.2)
ax.set_axisbelow(True)
ax.legend(frameon=False)
fig.text(.5,.015,"Sequential local benchmark; see benchmark_report.json for workload settings.",ha="center",fontsize=9)
fig.tight_layout(rect=(0,.045,1,1))
fig.savefig(ROOT / "results" / "comparison.png", dpi=180)
plt.close(fig)
print("Created results/comparison.png")
