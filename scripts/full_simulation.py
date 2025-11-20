# full_feasibility_sequence.py
# Old SeQUeNCe API version
# Runs full feasibility simulation with realistic topology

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

# ------------------------- Realistic Topology -------------------------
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

NODES = [
    "HQ", "RelayA", "RelayB", "Branch1",
    "RelayC", "RelayD", "Branch2",
    "RelayE", "RelayF", "Branch3"
]

ROUTING_ALGORITHMS = ["ShortestPath", "MaxFidelity", "TrustAware"]
MEMORY_STRATEGIES = ["Static", "DemandProportional"]
SCHEDULING_STRATEGIES = ["FCFS", "Priority"]

# ------------------------- Simple Entanglement Protocol -------------------------
class SimpleProtocol(EntanglementProtocol):
    def __init__(self, node, name):
        super().__init__(node, name)

    def is_ready(self):
        return True

    def start(self):
        # 90% success simplified
        if random.random() < 0.9:
            if self.node.components:
                self.node.components[0].fidelity = 0.99
            return True
        return False

    def memory_expire(self, mem): pass
    def received_message(self, src, msg): pass
    def set_others(self, others): pass

# ------------------------- Topology Class -------------------------
class MyTopology(Topology):
    def __init__(self, timeline):
        super().__init__(timeline)
    def _load(self, *args, **kwargs): pass

# ------------------------- Build Sequence Topology -------------------------
def build_sequence_topology():
    tl = Timeline(1e12)
    topo = MyTopology(tl)

    # Create nodes
    topo.nodes = []
    nodes_dict = {}
    for n in NODES:
        node = Node(n, tl)
        mem = Memory(name=f"{n}_mem", timeline=tl, fidelity=0.9, frequency=1e6,
                     efficiency=0.8, coherence_time=1e3, wavelength=1550)
        node.add_component(mem)
        proto = SimpleProtocol(node, f"{n}_protocol")
        node.add_component(proto)
        topo.nodes.append(node)
        nodes_dict[n] = node

    # Store links
    topo.links = SCENARIO_LINKS
    return tl, topo, nodes_dict

# ------------------------- Memory Allocation -------------------------
def allocate_memories(strategy, src_dst_pairs):
    mem_alloc = {}
    # Build adjacency graph
    graph = defaultdict(list)
    for a, b, _ in SCENARIO_LINKS:
        graph[a].append(b)
        graph[b].append(a)

    # BFS shortest path
    def find_path(src, dst):
        queue = [(src, [src])]
        visited = {src}
        while queue:
            node, path = queue.pop(0)
            if node == dst:
                return path
            for neigh in graph[node]:
                if neigh not in visited:
                    visited.add(neigh)
                    queue.append((neigh, path + [neigh]))
        return [src, dst]

    if strategy == "Static":
        for n in NODES:
            mem_alloc[n] = 10
    elif strategy == "DemandProportional":
        counts = defaultdict(int)
        for src, dst in src_dst_pairs:
            path_nodes = find_path(src, dst)
            for node in path_nodes:
                counts[node] += 1
        for n in NODES:
            mem_alloc[n] = max(2, counts[n] * 5)

    return mem_alloc

# ------------------------- Routing -------------------------
REAL_ROUTES = {
    "Branch1": ["HQ", "RelayA", "RelayB", "Branch1"],
    "Branch2": ["HQ", "RelayC", "RelayD", "Branch2"],
    "Branch3": ["HQ", "RelayE", "RelayF", "Branch3"]
}

def route_path(algorithm, src, dst):
    if algorithm == "ShortestPath":
        return REAL_ROUTES.get(dst, [src, dst])
    elif algorithm == "MaxFidelity":
        route = REAL_ROUTES[dst].copy()
        if random.random() < 0.1:
            route.insert(1, route[1] + "_alt")
        return route
    elif algorithm == "TrustAware":
        return REAL_ROUTES.get(dst, [src, dst])
    else:
        return [src, dst]

# ------------------------- Monte Carlo Simulation -------------------------
def simulate_route(route, mem_alloc, scheduling):
    hop_count = len(route) - 1
    base_qber = 0.01
    base_success = 0.9
    available_qubits = min(mem_alloc.get(n, 1) for n in route)

    successes = 0
    key_rates = []
    waiting_counts = []
    qber_list = []
    PRIORITY_ORDER = ["HQ->Branch1", "HQ->Branch2", "HQ->Branch3"]

    for _ in range(NUM_RUNS):
        if scheduling == "Priority":
            waiting = 0 if route[0] + "->" + route[-1] == PRIORITY_ORDER[0] else random.randint(0,2)
        else:
            waiting = random.randint(0,3)
        waiting_counts.append(waiting)

        success_prob = base_success
        qber_total = 0

        for node in route[:-1]:
            dist = 100
            hop_success = success_prob * (0.9995 ** dist)
            hop_qber = base_qber + random.uniform(0, 0.005) + 0.001 * dist

            if random.random() > hop_success:
                hop_qber += 0.1
                success_prob = 0

            qber_total += hop_qber

        qber_avg = qber_total / hop_count

        if available_qubits < 1 or success_prob == 0:
            continue

        successes += 1
        key_rates.append(1000.0 / hop_count / (1 + waiting))
        qber_list.append(qber_avg)

    success_rate = successes / NUM_RUNS
    avg_key_rate = mean(key_rates) if key_rates else 0.0
    avg_waiting = mean(waiting_counts)
    avg_qber = mean(qber_list) if qber_list else base_qber

    return hop_count, avg_qber, avg_key_rate, success_rate, avg_waiting

# ------------------------- Main Experiment -------------------------
def run_full_feasibility_sequence():
    tl, topo, nodes_dict = build_sequence_topology()
    rows = []

    for routing in ROUTING_ALGORITHMS:
        for mem_strategy in MEMORY_STRATEGIES:
            mem_alloc = allocate_memories(mem_strategy, SRC_DST_PAIRS)

            for scheduling in SCHEDULING_STRATEGIES:
                print(f"\n--- Routing={routing}, Memory={mem_strategy}, Scheduling={scheduling} ---")
                for src, dst in SRC_DST_PAIRS:
                    route = route_path(routing, src, dst)
                    hop, avg_qber, kr, succ, wait = simulate_route(route, mem_alloc, scheduling)

                    print(f"{src}->{dst} | hops={hop} | success={succ:.2f} | key_rate={kr:.1f} bps | waiting={wait:.2f}")

                    rows.append({
                        "routing": routing,
                        "memory_strategy": mem_strategy,
                        "scheduling": scheduling,
                        "src": src,
                        "dst": dst,
                        "route": "->".join(route),
                        "hop_count": hop,
                        "avg_QBER": avg_qber,
                        "avg_key_rate_bps": kr,
                        "success_rate": succ,
                        "avg_waiting_count": wait,
                        "min_qubits_on_route": min(mem_alloc[n] for n in route if n in mem_alloc)
                    })

    # Save CSV
    filename = "exports/full_simulation_metrics.csv"
    keys = rows[0].keys()
    with open(filename,"w",newline="") as f:
        writer = csv.DictWriter(f, keys)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved metrics to {filename}")

if __name__ == "__main__":
    random.seed(3)
    run_full_feasibility_sequence()
