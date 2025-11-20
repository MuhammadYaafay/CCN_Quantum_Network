# sim_runner_feasibility_realistic.py
# Run multi-scenario QKD feasibility experiments (old SeQUeNCe API compatible).
# Produces feasibility_results.csv

import csv
import random
from collections import defaultdict

from sequence.topology.topology import Topology
from sequence.topology.node import Node  # old version uses Node
from sequence.kernel.timeline import Timeline
from sequence.components.memory import Memory
from sequence.entanglement_management.entanglement_protocol import EntanglementProtocol

# -------------------------
# Simple entanglement protocol (old Sequence-compatible)
# -------------------------
class SimpleEntanglementProtocol(EntanglementProtocol):
    def __init__(self, node, name):
        super().__init__(node, name)

    def is_ready(self):
        return True

    def start(self):
        # simplified: 90% chance of successful entanglement
        if random.random() < 0.9:
            if self.node.components:
                self.node.components[0].fidelity = 0.99
            return True
        return False

    def memory_expire(self, mem):
        pass

    def received_message(self, src, msg):
        pass

    def set_others(self, others):
        pass

# -------------------------
# Topology for old Sequence
# -------------------------
class MyTopology(Topology):
    def __init__(self, timeline):
        super().__init__(timeline)
    def _load(self, *args, **kwargs):
        pass  # required by old version

# -------------------------
# Build realistic multi-branch HQ-Relay-Branch topology
# -------------------------
def build_network_from_links(links):
    timeline = Timeline(1e12)
    topo = MyTopology(timeline)

    node_names = set()
    for a, b, _ in links:
        node_names.add(a)
        node_names.add(b)

    topo.nodes = []
    for name in sorted(node_names):
        node = Node(name, timeline)
        mem = Memory(
            name=f"{name}_mem",
            timeline=timeline,
            fidelity=0.9,
            frequency=1e6,
            efficiency=0.8,
            coherence_time=1e3,
            wavelength=1550
        )
        node.add_component(mem)
        proto = SimpleEntanglementProtocol(node, f"{name}_protocol")
        node.add_component(proto)
        topo.nodes.append(node)

    topo.links = list(links)
    return timeline, topo

# -------------------------
# Routing algorithms (simplified)
# -------------------------
def shortest_path_routing(topo, src, dst, label):
    adj = defaultdict(list)
    for a, b, _ in topo.links:
        adj[a].append(b)
        adj[b].append(a)
    from collections import deque
    q = deque([[src]])
    seen = {src}
    while q:
        path = q.popleft()
        last = path[-1]
        if last == dst:
            return path
        for nb in adj.get(last, []):
            if nb not in seen:
                seen.add(nb)
                q.append(path + [nb])
    return [src, dst]

def max_fidelity_routing(topo, src, dst, label):
    return shortest_path_routing(topo, src, dst, label)

def trust_aware_routing(topo, src, dst, label):
    return shortest_path_routing(topo, src, dst, label)

# -------------------------
# Monte Carlo trial
# -------------------------
def simulate_single_trial(route, per_hop_qber=0.01, success_prob=0.9):
    hop_count = len(route) - 1
    for _ in range(hop_count):
        if random.random() > success_prob:
            return False, hop_count, 1.0, 0.0
    total_qber = hop_count * per_hop_qber
    key_rate = 1000.0 / hop_count
    return True, hop_count, total_qber / hop_count, key_rate

# -------------------------
# Realistic topology definition
# -------------------------
def get_realistic_scenarios():
    # HQ → Relays → Branches
    scenarios = {}

    # Multi-branch relayed network (~30–60 km per hop)
    scenarios["realistic_multi_branch"] = [
        ("HQ", "RelayA", 35), ("RelayA", "Branch1", 30),
        ("HQ", "RelayB", 50), ("RelayB", "Branch2", 25),
        ("HQ", "RelayC", 60), ("RelayC", "Branch3", 40)
    ]
    return scenarios

# -------------------------
# Experiment runner
# -------------------------
def run_experiments(scenarios, src_dst_pairs, routing_algorithms, num_runs=200):
    results = []
    for scen_label, links in scenarios.items():
        print(f"\n=== Scenario: {scen_label} ===")
        timeline, topo = build_network_from_links(links)

        for alg_name, alg_func in routing_algorithms.items():
            print(f"\n--- Algorithm: {alg_name} ---")
            for src, dst in src_dst_pairs:
                route = alg_func(topo, src, dst, scen_label)
                qbers, rates = [], []
                succ = 0
                hop_count = max(1, len(route) - 1)
                for _ in range(num_runs):
                    success, hops, qber, rate = simulate_single_trial(route)
                    if success:
                        succ += 1
                        qbers.append(qber)
                        rates.append(rate)
                success_rate = succ / num_runs
                q_avg = sum(qbers)/len(qbers) if qbers else 1.0
                k_avg = sum(rates)/len(rates) if rates else 0.0
                q_var = sum((x-q_avg)**2 for x in qbers)/len(qbers) if qbers else 0.0
                k_var = sum((x-k_avg)**2 for x in rates)/len(rates) if rates else 0.0

                row = {
                    "scenario": scen_label,
                    "algorithm": alg_name,
                    "src": src, "dst": dst,
                    "route": "->".join(route),
                    "hop_count": hop_count,
                    "QBER_avg": q_avg,
                    "QBER_var": q_var,
                    "KeyRate_avg": k_avg,
                    "KeyRate_var": k_var,
                    "Success_rate": success_rate,
                    "num_runs": num_runs
                }
                results.append(row)
                print(f"{src}->{dst} | route {route} | success {success_rate*100:.1f}% | QBER_avg {q_avg:.4f} | KeyRate_avg {k_avg:.1f} bps")
    return results

# -------------------------
# Main
# -------------------------
if __name__ == "__main__":
    random.seed(1)
    scenarios = get_realistic_scenarios()
    routing_algorithms = {
        "ShortestPath": shortest_path_routing,
        "MaxFidelity": max_fidelity_routing,
        "TrustAware": trust_aware_routing
    }
    src_dst_pairs = [("HQ", "Branch1"), ("HQ", "Branch2"), ("HQ", "Branch3")]

    results = run_experiments(scenarios, src_dst_pairs, routing_algorithms, num_runs=200)

    # Write CSV
    csv_file = "exports/feasibility_results_realistic.csv"
    keys = results[0].keys()
    with open(csv_file, "w", newline="") as f:
        writer = csv.DictWriter(f, keys)
        writer.writeheader()
        writer.writerows(results)
    print(f"\nWrote results to {csv_file}")
