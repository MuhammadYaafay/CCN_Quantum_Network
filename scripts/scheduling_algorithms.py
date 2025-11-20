"""
scheduling_comparison_sequence.py
Compare FCFS vs Priority scheduling in a QKD topology using old SeQUeNCe.
Produces: scheduling_metrics_sequence.csv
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
SPEED_OF_LIGHT_FIBER = 200_000  # km/s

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

SCHEDULING_STRATEGIES = ["FCFS", "Priority"]

# ---------------- Node memory ----------------
NODE_QUBITS = {
    "HQ": 10,
    "RelayA": 5, "RelayB": 5, "RelayC": 5,
    "RelayD": 5, "RelayE": 5, "RelayF": 5,
    "Branch1": 5, "Branch2": 5, "Branch3": 5
}

PRIORITY_ORDER = [
    "HQ->Branch1",
    "HQ->Branch2",
    "HQ->Branch3"
]

# ---------------- Simple Protocol ----------------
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

    def _load(self, conf_file=None): pass  # old SeQUeNCe requires this

# ---------------- Build Sequence Topology ----------------
def build_sequence_topology(links):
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
        node.add_component(mem)
        proto = SimpleProtocol(node, f"{name}_protocol")
        node.add_component(proto)
        topo.nodes.append(node)

    topo.links = list(links)
    return tl, topo

# ---------------- Pathfinding ----------------
def find_path_bfs(links, src, dst):
    from collections import deque
    adj = defaultdict(list)
    for a,b,_ in links:
        adj[a].append(b)
        adj[b].append(a)

    q = deque([[src]])
    visited = {src}
    while q:
        path = q.popleft()
        last = path[-1]
        if last == dst:
            return path
        for nb in adj[last]:
            if nb not in visited:
                visited.add(nb)
                q.append(path + [nb])
    return [src,dst]

# ---------------- Simulate a route ----------------
def simulate_route(route, strategy):
    hop_count = len(route)-1
    available_qubits = min(NODE_QUBITS[n] for n in route)

    successes = 0
    key_rates = []
    waiting_counts = []

    pair_name = route[0]+"->"+route[-1]

    for _ in range(NUM_RUNS):
        # Waiting simulation
        if strategy == "Priority":
            waiting = random.randint(0,1) if pair_name == PRIORITY_ORDER[0] else random.randint(1,3)
        else:
            waiting = random.randint(1,4)
        waiting_counts.append(waiting)

        # Success simulation
        if available_qubits < 1 or any(random.random() > 0.9 for _ in range(hop_count)):
            continue

        successes += 1
        key_rates.append(1000.0/hop_count)

    success_rate = successes/NUM_RUNS
    avg_key_rate = mean(key_rates) if key_rates else 0
    avg_waiting = mean(waiting_counts)
    eff_key_rate = avg_key_rate*success_rate

    # Latency RTT in ms
    dist_map = {(a,b):d for a,b,d in SCENARIO_LINKS}
    dist_map.update({(b,a):d for a,b,d in SCENARIO_LINKS})
    total_km = sum(dist_map[(route[i],route[i+1])] for i in range(len(route)-1))
    latency_ms_rtt = 2*total_km/SPEED_OF_LIGHT_FIBER*1000

    return hop_count, avg_key_rate, success_rate, avg_waiting, eff_key_rate, latency_ms_rtt

# ---------------- Main Runner ----------------
def run_scheduling_comparison_sequence():
    tl, topo = build_sequence_topology(SCENARIO_LINKS)
    rows = []

    for strategy in SCHEDULING_STRATEGIES:
        print(f"\n--- Strategy: {strategy} ---")
        for src,dst in SRC_DST_PAIRS:
            route = find_path_bfs(SCENARIO_LINKS, src, dst)
            hop, kr, succ, wait, eff_kr, lat = simulate_route(route, strategy)

            print(f"{src}->{dst} | hops={hop} | success={succ:.2f} | key_rate={kr:.1f} bps | eff_key={eff_kr:.1f} | waiting={wait:.2f} | latency={lat:.2f} ms")

            rows.append({
                "strategy": strategy,
                "src": src,
                "dst": dst,
                "route": "->".join(route),
                "hop_count": hop,
                "avg_key_rate_bps": kr,
                "success_rate": succ,
                "avg_waiting": wait,
                "effective_key_rate_bps": eff_kr,
                "latency_ms_rtt": lat
            })

    # Write CSV
    import os
    os.makedirs("exports", exist_ok=True)
    filename = "exports/scheduling_metrics.csv"
    with open(filename,"w",newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved {filename}")

if __name__ == "__main__":
    random.seed(3)
    run_scheduling_comparison_sequence()
