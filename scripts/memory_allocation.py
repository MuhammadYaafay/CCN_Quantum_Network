"""
memory_allocation_sequence.py
Compare static vs demand-proportional quantum memory allocation strategies
over a QKD topology using old SeQUeNCe API.
"""

import csv
import random
from collections import defaultdict
from statistics import mean

from sequence.topology.topology import Topology
from sequence.topology.node import Node
from sequence.kernel.timeline import Timeline
from sequence.components.memory import Memory
from sequence.entanglement_management.entanglement_protocol import EntanglementProtocol

NUM_RUNS = 200

# ---------------- Topology ----------------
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

SRC_DST_PAIRS = [
    ("HQ", "Branch1"),
    ("HQ", "Branch2"),
    ("HQ", "Branch3")
]


# ---------------- Memory allocation strategies ----------------
MEMORY_STRATEGIES = ["Static", "DemandProportional"]

# ---------------- Simple protocol ----------------
class SimpleProtocol(EntanglementProtocol):
    def __init__(self, node, name):
        super().__init__(node, name)
    def is_ready(self): return True
    def start(self): return random.random() < 0.9
    def memory_expire(self, mem): pass
    def received_message(self, src, msg): pass
    def set_others(self, others): pass

# ---------------- Topology class ----------------
class MyTopology(Topology):
    def __init__(self, timeline):
        super().__init__(timeline)
    def _load(self, conf_file=None): pass

# ---------------- Build Sequence Topology ----------------
def build_sequence_topology(links, memory_per_node):
    tl = Timeline(1e12)
    topo = MyTopology(tl)

    node_names = set()
    for a,b,_ in links:
        node_names.add(a)
        node_names.add(b)

    topo.nodes = []
    for name in sorted(node_names):
        node = Node(name, tl)
        mem = Memory(
            name=f"{name}_mem", timeline=tl,
            fidelity=0.9, frequency=1e6,
            efficiency=0.8, coherence_time=1e3,
            wavelength=1550
        )
        mem.capacity = memory_per_node.get(name, 5)
        node.add_component(mem)
        proto = SimpleProtocol(node, f"{name}_protocol")
        node.add_component(proto)
        topo.nodes.append(node)

    topo.links = list(links)
    return tl, topo

# ---------------- Memory allocation functions ----------------
def allocate_memories(strategy, nodes, src_dst_pairs):
    mem_alloc = {}
    if strategy == "Static":
        for n in nodes:
            mem_alloc[n] = 10
    elif strategy == "DemandProportional":
        counts = defaultdict(int)
        for src,dst in src_dst_pairs:
            # find relay between HQ and branch
            relay = None
            for a,b,_ in SCENARIO_LINKS:
                if a == src and "Relay" in b and dst in [d for x,d,_ in SCENARIO_LINKS if x==b]:
                    relay = b
                    break
            path_nodes = [src]
            if relay: path_nodes.append(relay)
            path_nodes.append(dst)
            for node in path_nodes:
                counts[node] += 1
        for n in nodes:
            mem_alloc[n] = max(2, counts[n]*5)
    return mem_alloc

# ---------------- BFS pathfinding ----------------
def find_path_bfs(links, src, dst):
    from collections import deque
    adj = defaultdict(list)
    for a,b,_ in links:
        adj[a].append(b)
        adj[b].append(a)
    q = deque([[src]])
    seen = {src}
    while q:
        path = q.popleft()
        last = path[-1]
        if last == dst:
            return path
        for nb in adj[last]:
            if nb not in seen:
                seen.add(nb)
                q.append(path+[nb])
    return [src,dst]

# ---------------- Simulate route ----------------
def simulate_route_with_memory(route, mem_alloc, per_hop_qber=0.01, per_hop_success=0.90):
    hop_count = max(1, len(route)-1)
    available_qubits = min(mem_alloc.get(n,1) for n in route)

    successes = 0
    qbers = []
    key_rates = []

    for _ in range(NUM_RUNS):
        if available_qubits < 1 or any(random.random() > per_hop_success for _ in range(hop_count)):
            continue
        successes += 1
        # small random QBER variation
        qbers.append(per_hop_qber + random.uniform(0,0.002))
        key_rates.append(1000.0/hop_count)

    success_rate = successes/NUM_RUNS
    avg_qber = mean(qbers) if qbers else 1.0
    avg_key_rate = mean(key_rates) if key_rates else 0.0
    return hop_count, avg_qber, avg_key_rate, success_rate

# ---------------- Run experiments ----------------
def run_memory_comparison_sequence():
    nodes = sorted({n for link in SCENARIO_LINKS for n in link[:2]} | {dst for _,dst in SRC_DST_PAIRS})
    rows = []

    for strategy in MEMORY_STRATEGIES:
        mem_alloc = allocate_memories(strategy, nodes, SRC_DST_PAIRS)
        tl, topo = build_sequence_topology(SCENARIO_LINKS, mem_alloc)

        print(f"\n--- Memory allocation strategy: {strategy} ---")
        for src,dst in SRC_DST_PAIRS:
            route = find_path_bfs(SCENARIO_LINKS, src, dst)
            hop_count, avg_qber, avg_key_rate, success_rate = simulate_route_with_memory(route, mem_alloc)
            print(f"{src}->{dst} | hops={hop_count} | success={success_rate:.2f} | avg_key_rate={avg_key_rate:.1f} bps | avg_QBER={avg_qber:.3f}")

            row = {
                "strategy": strategy,
                "src": src,
                "dst": dst,
                "route": "->".join(route),
                "hop_count": hop_count,
                "avg_QBER": avg_qber,
                "KeyRate_avg": avg_key_rate,
                "success_rate": success_rate,
                "allocated_qubits_min_node": min(mem_alloc[n] for n in route)
            }
            rows.append(row)

    # Save CSV
    import os
    os.makedirs("exports", exist_ok=True)
    filename = "exports/memory_allocation_metrics_sequence.csv"
    with open(filename,"w",newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved {filename}")

if __name__ == "__main__":
    random.seed(1)
    run_memory_comparison_sequence()
