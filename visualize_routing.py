"""
visualize_feasibility_results.py
Reads feasibility_results_realistic.csv and generates plots using Matplotlib + Seaborn.
"""

import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os

# --------------------- Load Data ---------------------
INPUT_FILE = "feasibility_results_realistic.csv"
OUTPUT_DIR = "exports/plots"

os.makedirs(OUTPUT_DIR, exist_ok=True)

df = pd.read_csv(INPUT_FILE)

# Create a readable route label
df['route_label'] = df['src'] + "→" + df['dst']

# Compute Effective Key Rate
df['Effective_KeyRate'] = df['KeyRate_avg'] * df['Success_rate']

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
    y="Success_rate",
    hue="route_label",
    palette="viridis"
)
plt.ylabel("Success Rate")
plt.ylim(0, 1)
plt.title("Success Rate per Routing Algorithm")
save_plot("success_rate_by_algorithm.png")


# ======================================================
# 2. Effective Key Rate
# ======================================================
plt.figure(figsize=(8, 5))
sns.barplot(
    data=df,
    x="algorithm",
    y="Effective_KeyRate",
    hue="route_label",
    palette="cubehelix"
)
plt.ylabel("Effective Key Rate (bps)")
plt.title("Effective Key Rate per Routing Algorithm")
save_plot("effective_key_rate.png")


# ======================================================
# 3. Average QBER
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
plt.title("Average QBER per Routing Algorithm")
save_plot("qber_avg.png")


# ======================================================
# 4. QBER Variance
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


print("\nAll plots saved to:", OUTPUT_DIR)
