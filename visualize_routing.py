"""
visualize_routing_results.py
Reads routing_algorithm.csv and generates plots using Matplotlib + Seaborn.
"""

import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os

# --------------------- Load Data ---------------------
INPUT_FILE = "exports/routing_algorithm.csv"
OUTPUT_DIR = "exports/plots"

os.makedirs(OUTPUT_DIR, exist_ok=True)

df = pd.read_csv(INPUT_FILE)

# Improve readability
df['route_label'] = df['src'] + "→" + df['dst']

sns.set(style="whitegrid", font_scale=1.2)


# --------------------- Helper ---------------------
def save_plot(name):
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, name), dpi=300)
    plt.close()


# ======================================================
# 1. Success Rate by Routing Algorithm
# ======================================================

plt.figure(figsize=(8, 5))
sns.barplot(
    data=df,
    x="algorithm",
    y="success_rate",
    hue="route_label",
    palette="viridis"
)
plt.ylabel("Success Rate")
plt.title("Success Rate per Routing Algorithm")
save_plot("success_rate_by_algorithm.png")


# ======================================================
# 3. Effective Key Rate
# ======================================================

plt.figure(figsize=(8, 5))
sns.barplot(
    data=df,
    x="algorithm",
    y="effective_key_bps",
    hue="route_label",
    palette="cubehelix"
)
plt.ylabel("Effective Key Rate (bps)")
plt.title("Effective Key Rate (Key Rate × Success Rate)")
save_plot("effective_key_rate.png")


# ======================================================
# 4. QBER (Avg)
# ======================================================

plt.figure(figsize=(8, 5))
sns.barplot(
    data=df,
    x="algorithm",
    y="QBER_avg",
    hue="route_label",
    palette="rocket"
)
plt.ylabel("QBER (avg)")
plt.title("QBER per Routing Algorithm")
save_plot("qber_avg.png")


# ======================================================
# 5. QBER Variance
# ======================================================

plt.figure(figsize=(8, 5))
sns.barplot(
    data=df,
    x="algorithm",
    y="QBER_var",
    hue="route_label",
    palette="flare"
)
plt.ylabel("QBER Variance")
plt.title("QBER Variance per Routing Algorithm")
save_plot("qber_variance.png")


# ======================================================
# 6. Latency (RTT ms)
# ======================================================

plt.figure(figsize=(8, 5))
sns.barplot(
    data=df,
    x="algorithm",
    y="latency_ms_rtt",
    hue="route_label",
    palette="crest"
)
plt.ylabel("Latency (ms RTT)")
plt.title("Latency per Routing Algorithm")
save_plot("latency_rtt.png")




print("\nAll plots saved to:", OUTPUT_DIR)
