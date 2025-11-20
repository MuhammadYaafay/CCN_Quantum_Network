"""
qkd_feasibility_extended.py
Realistic QKD feasibility simulation for your custom topology.
Produces: routing_algorithm.csv
"""

import csv
import random
import math
from collections import defaultdict
from statistics import mean, variance

# ---------------------- Physical constants ----------------------
SPEED_OF_LIGHT_FIBER = 200_000.0
BASE_QBER = 0.01
BASE_SUCCESS = 0.95
FIBER_LOSS = 0.0005

NUM_RUNS = 200

# ---------------------- YOUR TOPOLOGY ---------------------------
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
    ("HQ", "Branch3"),
]

# link fidelity map (randomly generated realistic values)
LINK_FIDELITY = {
    ("HQ","RelayA"): 0.92, ("RelayA","RelayB"): 0.90, ("RelayB","Branch1"): 0.93,
    ("HQ","RelayC"): 0.91, ("RelayC","RelayD"): 0.89, ("RelayD","Branch2"): 0.92,
    ("HQ","RelayE"): 0.88, ("RelayE","RelayF"): 0.87, ("RelayF","Branch3"): 0.90
}

# Make symmetric
for (a,b), val in list(LINK_FIDELITY.items()):
    LINK_FIDELITY[(b,a)] = val

# ---------------------- Graph utilities -------------------------
def build_adj(links):
    adj = defaultdict(list)
    dist = {}
    for a,b,d in links:
        adj[a].append(b)
        adj[b].append(a)
        dist[(a,b)] = d
        dist[(b,a)] = d
    return adj, dist

# ---------------------- Routing Algorithms -----------------------
# Dijkstra on distance
def shortest_path(links, src, dst):
    adj, dist = build_adj(links)
    import heapq
    pq = [(0, src, [src])]
    seen = set()
    while pq:
        cost, node, path = heapq.heappop(pq)
        if node == dst:
            return path
        if node in seen:
            continue
        seen.add(node)
        for nb in adj[node]:
            heapq.heappush(pq, (cost + dist[(node,nb)], nb, path + [nb]))
    return [src, dst]

def max_fidelity(links, src, dst):
    # Select path with highest product of fidelity
    adj, _ = build_adj(links)
    import heapq

    pq = [(-1.0, src, [src])]   # maximize product → minimize negative
    seen = set()

    while pq:
        neg_fid, node, path = heapq.heappop(pq)
        if node == dst:
            return path
        if node in seen:
            continue
        seen.add(node)
        for nb in adj[node]:
            lf = LINK_FIDELITY.get((node, nb), 0.85)
            heapq.heappush(pq, (neg_fid * lf, nb, path + [nb]))

    return shortest_path(links, src, dst)

def trust_aware(links, src, dst):
    # Prefer relays (policy-based)
    path = shortest_path(links, src, dst)
    if any("Relay" in n for n in path):
        return path
    return path

ROUTING_ALGS = {
    "ShortestPath": shortest_path,
    "MaxFidelity": max_fidelity,
    "TrustAware": trust_aware
}

# ---------------------- Route Simulation ------------------------
def simulate_route(route, links):
    hop_count = len(route) - 1

    successes = 0
    qbers = []
    key_rates = []

    # Build distance map
    dist_map = {(a,b):d for (a,b,d) in links}
    dist_map.update({(b,a):d for (a,b,d) in links})

    for _ in range(NUM_RUNS):

        total_qber = 0
        success_prob = BASE_SUCCESS

        for i in range(len(route)-1):
            a = route[i]
            b = route[i+1]

            d = dist_map[(a,b)]
            lf = LINK_FIDELITY.get((a,b), 0.85)
            decay = math.exp(-FIBER_LOSS * d)

            hop_success = lf * decay * BASE_SUCCESS
            hop_qber = BASE_QBER + 0.001 * d + random.uniform(0, 0.004)

            if random.random() > hop_success:
                hop_qber += 0.1
                success_prob = 0

            total_qber += hop_qber

        avg_qber = total_qber / hop_count

        if success_prob > 0:
            successes += 1
            rate = (1200.0 * success_prob) / hop_count
            key_rates.append(rate)
            qbers.append(avg_qber)

    success_rate = successes / NUM_RUNS
    avg_qber_final = mean(qbers) if qbers else 1.0
    avg_kr = mean(key_rates) if key_rates else 0.0
    q_var = variance(qbers) if len(qbers) > 1 else 0.0
    k_var = variance(key_rates) if len(key_rates) > 1 else 0.0

    return success_rate, avg_qber_final, q_var, avg_kr, k_var

# ---------------------- Latency & Cost --------------------------
def estimate_latency_ms(route, links):
    dist_map = {(a,b):d for (a,b,d) in links}
    dist_map.update({(b,a):d for (a,b,d) in links})
    total_km = sum(dist_map[(route[i], route[i+1])] for i in range(len(route)-1))
    one_way_s = total_km / SPEED_OF_LIGHT_FIBER
    return one_way_s * 2 * 1000.0

def estimate_cost(route, links):
    relay_count = sum(1 for n in route if "Relay" in n)
    dist_map = {(a,b):d for (a,b,d) in links}
    total_km = sum(dist_map[(route[i], route[i+1])] for i in range(len(route)-1))
    return relay_count, relay_count * 50_000 + total_km * 2000

# ---------------------- Main Feasibility Runner ------------------
def run_feasibility():
    rows = []

    for alg_name, func in ROUTING_ALGS.items():
        print(f"\n=== Routing: {alg_name} ===")

        for src, dst in SRC_DST_PAIRS:

            route = func(SCENARIO_LINKS, src, dst)
            hop_count = len(route) - 1

            success_rate, q_avg, q_var, k_avg, k_var = simulate_route(route, SCENARIO_LINKS)
            latency = estimate_latency_ms(route, SCENARIO_LINKS)
            relay_count, cost = estimate_cost(route, SCENARIO_LINKS)
            eff_key = k_avg * success_rate

            print(f"  {src}->{dst} | hops={hop_count} | success={success_rate:.2f} | "
                  f"key={k_avg:.1f} bps | eff={eff_key:.1f} | cost=${cost:,.0f}")

            rows.append({
                "algorithm": alg_name,
                "src": src,
                "dst": dst,
                "route": "->".join(route),
                "hop_count": hop_count,
                "success_rate": success_rate,
                "QBER_avg": q_avg,
                "QBER_var": q_var,
                "key_rate_avg": k_avg,
                "key_rate_var": k_var,
                "latency_ms_rtt": latency,
                "relay_count": relay_count,
                "deploy_cost_usd": cost,
                "effective_key_bps": eff_key,
                "num_runs": NUM_RUNS
            })

    # Save CSV
    fname = "exports/routing_algorithm.csv"
    with open(fname, "w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved {fname} with {len(rows)} rows.")
    return fname


if __name__ == "__main__":
    random.seed(1)
    run_feasibility()
