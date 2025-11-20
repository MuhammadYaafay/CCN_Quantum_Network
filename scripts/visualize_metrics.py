"""
visualize_metrics_sequence.py
Visualize QKD feasibility metrics from SeQUeNCe full simulation output
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ---------------- Load CSV ----------------
filename = "exports/full_simulation_metrics.csv"  # Sequence-based simulation output
df = pd.read_csv(filename)

# ---------------- Set Seaborn style ----------------
sns.set(style="whitegrid", font_scale=1.2)

# ---------------- 1. Average Key Rate by Routing Algorithm and Memory Strategy ----------------
plt.figure(figsize=(9,6))
sns.barplot(
    data=df,
    x="routing",
    y="avg_key_rate_bps",
    hue="memory_strategy",
    ci=None,
    palette="Blues_d"
)
plt.title("Average Key Rate by Routing Algorithm and Memory Strategy")
plt.ylabel("Avg Key Rate (bps)")
plt.xlabel("Routing Algorithm")
plt.legend(title="Memory Strategy")
plt.tight_layout()
plt.show()

# ---------------- 2. Success Rate by Scheduling and Routing ----------------
plt.figure(figsize=(9,6))
sns.barplot(
    data=df,
    x="scheduling",
    y="success_rate",
    hue="routing",
    ci=None,
    palette="Greens_d"
)
plt.title("Success Rate by Scheduling Strategy and Routing Algorithm")
plt.ylabel("Success Rate (0-1)")
plt.xlabel("Scheduling Strategy")
plt.legend(title="Routing")
plt.tight_layout()
plt.show()

# ---------------- 3. Heatmap of Avg QBER ----------------
# Pivot table: rows=routing+memory, cols=scheduling, values=avg_QBER
heatmap_data = df.pivot_table(
    index=["routing", "memory_strategy"],
    columns="scheduling",
    values="avg_QBER",
    aggfunc="mean"
)

plt.figure(figsize=(8,5))
sns.heatmap(heatmap_data, annot=True, fmt=".3f", cmap="Reds")
plt.title("Average QBER by Routing, Memory, and Scheduling")
plt.ylabel("Routing + Memory")
plt.xlabel("Scheduling Strategy")
plt.tight_layout()
plt.show()

# ---------------- 4. Average Waiting Time ----------------
plt.figure(figsize=(9,6))
sns.barplot(
    data=df,
    x="scheduling",
    y="avg_waiting_count",
    hue="routing",
    ci=None,
    palette="Purples_d"
)
plt.title("Average Waiting Time by Scheduling Strategy and Routing")
plt.ylabel("Avg Waiting Count")
plt.xlabel("Scheduling Strategy")
plt.legend(title="Routing")
plt.tight_layout()
plt.show()

# ---------------- 5. Key Rate vs Success Rate Scatter ----------------
plt.figure(figsize=(9,6))
sns.scatterplot(
    data=df,
    x="avg_key_rate_bps",
    y="success_rate",
    hue="routing",
    style="memory_strategy",
    s=120,
    palette="Set1"
)
plt.title("Key Rate vs Success Rate")
plt.xlabel("Avg Key Rate (bps)")
plt.ylabel("Success Rate")
plt.legend(title="Routing + Memory Strategy")
plt.tight_layout()
plt.show()
