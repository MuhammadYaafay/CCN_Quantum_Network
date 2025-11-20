import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ---------- Load CSV ----------
FILE = "exports/scheduling_metrics.csv"
df = pd.read_csv(FILE)

sns.set_style("whitegrid")
palette = sns.color_palette("Set2")

# ---------- Metrics to plot ----------
metrics = [
    ("success_rate", "Success Rate"),
    ("avg_key_rate_bps", "Average Key Rate (bps)"),
    ("avg_waiting", "Average Waiting")
]

# ---------- Plot each metric ----------
for metric, title in metrics:
    plt.figure(figsize=(8,5))
    sns.barplot(
        data=df,
        x="dst",
        y=metric,
        hue="strategy",
        palette=palette
    )
    plt.title(f"{title} per Scheduling Strategy")
    plt.xlabel("Destination Branch")
    plt.ylabel(title)
    plt.ylim(0, df[metric].max()*1.2)
    plt.legend(title="Scheduling Strategy")
    plt.tight_layout()
    
    plt.show()
