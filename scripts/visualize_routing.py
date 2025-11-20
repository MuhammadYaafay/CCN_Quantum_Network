"""
visualize_routing_sequence.py
Visualize Sequence-based routing feasibility metrics
"""

import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os

INPUT_FILE = "exports/routing_metrics.csv"

# --------------------- Load Data ---------------------
df = pd.read_csv(INPUT_FILE)
df['route_label'] = df['src'] + "→" + df['dst']
sns.set(style="whitegrid", font_scale=1.2)



# --------------------- 1. Success Rate ---------------------
plt.figure(figsize=(10,6))
sns.barplot(
    data=df,
    x="algorithm",
    y="success_rate",
    hue="route_label",
    palette="viridis",
    ci=None
)
plt.ylabel("Success Rate (0-1)")
plt.title("Success Rate per Routing Algorithm")
plt.xticks(rotation=0)
plt.show()

# --------------------- 2. Average Key Rate ---------------------
plt.figure(figsize=(10,6))
sns.barplot(
    data=df,
    x="algorithm",
    y="key_rate_avg",
    hue="route_label",
    palette="cubehelix",
    ci=None
)
plt.ylabel("Average Key Rate (bps)")
plt.title("Average Key Rate per Routing Algorithm")
plt.xticks(rotation=0)
plt.show()

# --------------------- 3. Average QBER ---------------------
plt.figure(figsize=(10,6))
sns.barplot(
    data=df,
    x="algorithm",
    y="QBER_avg",
    hue="route_label",
    palette="rocket",
    ci=None
)
plt.ylabel("Average QBER")
plt.title("Average QBER per Routing Algorithm")
plt.xticks(rotation=0)
plt.show()

# --------------------- 4. QBER Variance ---------------------
plt.figure(figsize=(10,6))
sns.barplot(
    data=df,
    x="algorithm",
    y="QBER_var",
    hue="route_label",
    palette="flare",
    ci=None
)
plt.ylabel("QBER Variance")
plt.title("QBER Variance per Routing Algorithm")
plt.xticks(rotation=0)
plt.show()

# --------------------- 5. Hop Count ---------------------
plt.figure(figsize=(10,6))
sns.barplot(
    data=df,
    x="algorithm",
    y="hop_count",
    hue="route_label",
    palette="crest",
    ci=None
)
plt.ylabel("Number of Hops")
plt.title("Hop Count per Routing Algorithm")
plt.xticks(rotation=0)
plt.show()
