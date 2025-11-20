"""
visualize_topology.py
Visualize the realistic QKD network topology with nodes and edges.
"""

import matplotlib.pyplot as plt
import networkx as nx

# ---------------- New Realistic Topology ----------------
# Nodes
NODES = [
    "HQ",
    "RelayA", "RelayB", "Branch1",
    "RelayC", "RelayD", "Branch2",
    "RelayE", "RelayF", "Branch3"
]

# Links (edges)
SCENARIO_LINKS = [
    ("HQ", "RelayA", 35),
    ("RelayA", "RelayB", 40),
    ("RelayB", "Branch1", 30),

    ("HQ", "RelayC", 50),
    ("RelayC", "RelayD", 45),
    ("RelayD", "Branch2", 25),

    ("HQ", "RelayE", 60),
    ("RelayE", "RelayF", 55),
    ("RelayF", "Branch3", 40)
]

# Extract simple edge pairs for NetworkX
EDGES = [(a, b) for (a, b, d) in SCENARIO_LINKS]

# Distance map for labeling
DISTANCES = {(a, b): d for (a, b, d) in SCENARIO_LINKS}

# ---------------- Build Graph ----------------
G = nx.Graph()
G.add_nodes_from(NODES)
G.add_edges_from(EDGES)

# ---------------- Layout ----------------
# spring_layout gives clean, readable diagrams
pos = nx.spring_layout(G, k=1.1, seed=7)

# ---------------- Draw Graph ----------------
plt.figure(figsize=(10, 7))

nx.draw_networkx_nodes(G, pos, node_color='lightblue', node_size=1400, edgecolors='black')
nx.draw_networkx_edges(G, pos, width=2, edge_color='gray')
nx.draw_networkx_labels(G, pos, font_size=10, font_weight='bold')

# Edge labels (distance in km)
edge_labels = {(a, b): f"{DISTANCES[(a, b)]} km" for (a, b) in EDGES}
nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_color='red')

plt.title("Realistic QKD Network Topology", fontsize=16)
plt.axis('off')
plt.tight_layout()
plt.show()
