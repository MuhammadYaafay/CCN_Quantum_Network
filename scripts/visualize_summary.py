"""
summary_metrics_plot_sequence.py
Visualize Key Rate, Success Rate, and QBER for SeQUeNCe simulation results
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ---------------- Load CSV ----------------
filename = "exports/full_simulation_metrics.csv"  # updated for Sequence output
df = pd.read_csv(filename)

# ---------------- Create combination label ----------------
df["combination"] = df["routing"] + " | " + df["memory_strategy"] + " | " + df["scheduling"]

# ---------------- Set Seaborn style ----------------
sns.set(style="whitegrid", font_scale=1.2)

# ---------------- Create figure with 3 subplots ----------------
fig, axes = plt.subplots(3, 1, figsize=(14, 18), sharex=True)

# ---------------- 1. Avg Key Rate ----------------
sns.barplot(
    data=df,
    x="combination",
    y="avg_key_rate_bps",
    ax=axes[0],
    palette="Blues_d",
    ci=None
)
axes[0].set_ylabel("Avg Key Rate (bps)")
axes[0].set_title("Average Key Rate per Strategy Combination")
axes[0].tick_params(axis='x', rotation=90)

# ---------------- 2. Success Rate ----------------
sns.barplot(
    data=df,
    x="combination",
    y="success_rate",
    ax=axes[1],
    palette="Greens_d",
    ci=None
)
axes[1].set_ylabel("Success Rate (0-1)")
axes[1].set_title("Success Rate per Strategy Combination")
axes[1].tick_params(axis='x', rotation=90)

# ---------------- 3. Avg QBER ----------------
sns.barplot(
    data=df,
    x="combination",
    y="avg_QBER",
    ax=axes[2],
    palette="Reds_d",
    ci=None
)
axes[2].set_ylabel("Avg QBER")
axes[2].set_title("Average QBER per Strategy Combination")
axes[2].tick_params(axis='x', rotation=90)

plt.xlabel("Routing | Memory | Scheduling")
plt.tight_layout()
plt.show()
