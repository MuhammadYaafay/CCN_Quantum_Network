"""
BB84_QKD_Simulation_full.py

A complete, runnable BB84 QKD simulation script with:
- A SeQUeNCe-compatible topology (if SeQUeNCe is installed)
- A fallback pure-Python stochastic BB84 simulator if SeQUeNCe isn't available
- Realistic key-rate calculation (sifting, error estimation, simple error correction/PA estimate)
- Network visualization for a 3-node fiber network: Islamabad -> Lahore -> Karachi

Usage:
    python BB84_QKD_Simulation_full.py

You can customize parameters at the top or via command-line arguments.

Dependencies (install inside your venv):
    pip install numpy matplotlib networkx

Optional (for SeQUeNCe integration):
    pip install sequence   # if you actually use the Sequence simulator package

Note: The fallback BB84 simulator does a photon-by-photon Monte Carlo model and
returns a key rate estimate (bits/sec) computed from the simulated raw counts and
the supplied pulse rate.
"""

import sys
import math
import argparse
import random
import time
from collections import Counter

import numpy as np
import networkx as nx
import matplotlib.pyplot as plt

# Simulation defaults
DEFAULT_PULSE_RATE = 1e6       # pulses per second (1 MHz)
DEFAULT_RUN_TIME = 10.0        # seconds to simulate
DEFAULT_QBER_THRESHOLD = 0.11 # abort threshold (11%)
DEFAULT_DARK_COUNT_RATE = 100  # counts per second per detector
DEFAULT_DETECTION_EFFICIENCY = 0.2
DEFAULT_FIBER_LOSS_DB_PER_KM = 0.2  # typical 0.2 dB/km
SPEED_OF_LIGHT_IN_FIBER = 2e8   # m/s (approx)


# ---------- Utility functions for optical losses ----------

def attenuation_factor(distance_m, loss_db_per_km=DEFAULT_FIBER_LOSS_DB_PER_KM):
    """Return the probability that a photon survives the fiber of given distance (meters)."""
    km = distance_m / 1000.0
    loss_db = loss_db_per_km * km
    factor = 10 ** (-loss_db / 10.0)
    return factor


# ---------- Simple BB84 Monte Carlo simulator (fallback) ----------
class SimpleBB84Simulator:
    """Monte Carlo BB84 simulator between two nodes (Alice->Bob).

    - models basis choice, photon loss, detection efficiency, dark counts
    - computes raw key, sifting, QBER, and an estimated secure key length
    """

    def __init__(self,
                 distance_m=50e3,
                 pulse_rate=DEFAULT_PULSE_RATE,
                 run_time=DEFAULT_RUN_TIME,
                 detection_eff=DEFAULT_DETECTION_EFFICIENCY,
                 dark_count_rate=DEFAULT_DARK_COUNT_RATE,
                 fiber_loss_db_per_km=DEFAULT_FIBER_LOSS_DB_PER_KM,
                 depolarizing_error=0.01,
                 verbose=False):
        self.distance = distance_m
        self.pulse_rate = pulse_rate
        self.run_time = run_time
        self.detection_eff = detection_eff
        self.dark_count_rate = dark_count_rate
        self.fiber_loss_db_per_km = fiber_loss_db_per_km
        self.depolarizing_error = depolarizing_error
        self.verbose = verbose

        # derived
        self.num_pulses = int(self.pulse_rate * self.run_time)
        self.atten = attenuation_factor(self.distance, self.fiber_loss_db_per_km)
        # dark probability per pulse window (approx)
        # assume detector gate width = 1/pulse_rate (one time-bin)
        gate_time = 1.0 / self.pulse_rate
        self.dark_prob_per_gate = min(1.0, self.dark_count_rate * gate_time)

    def run(self):
        # counters
        sent = 0
        detected = 0
        sifted_bits = []  # tuples (alice_bit, bob_bit)

        for i in range(self.num_pulses):
            # Alice chooses random bit and basis (0 = Z, 1 = X)
            a_bit = random.randint(0, 1)
            a_basis = random.randint(0, 1)

            # Photon transmitted: survives fiber with prob = atten * detection_eff
            photon_survives = random.random() < (self.atten * self.detection_eff)

            # Detector click due to signal
            signal_click = photon_survives

            # Detector click due to dark counts (independent)
            dark_click = random.random() < self.dark_prob_per_gate

            if not (signal_click or dark_click):
                # no detection
                continue

            # Bob chooses basis
            b_basis = random.randint(0, 1)

            # If both click (dark + signal) we'll assume the signal dominates for bit value,
            # but dark can cause errors when signal absent. We'll implement a simplified model.

            if not signal_click and dark_click:
                # dark-only click -> random bit
                b_bit = random.randint(0, 1)
            else:
                # signal present: ideal transmission with depolarizing error
                if random.random() < self.depolarizing_error:
                    b_bit = 1 - a_bit  # flip
                else:
                    b_bit = a_bit

            sent += 1
            detected += 1

            # Sifting: keep only when bases match
            if a_basis == b_basis:
                sifted_bits.append((a_bit, b_bit))

        # compute statistics
        num_sifted = len(sifted_bits)
        if num_sifted == 0:
            qber = None
        else:
            errors = sum(1 for (a, b) in sifted_bits if a != b)
            qber = errors / num_sifted

        # Estimate secure key length using asymptotic Shor-Preskill bound approximation
        # For simplicity: secure_key ≈ sifted * [1 - h2(qber) - leak_ec]
        # where leak_ec ≈ 1.1 * h2(qber) (approximate inefficiency)
        def h2(x):
            if x == 0 or x is None:
                return 0.0
            x = min(max(x, 1e-12), 1 - 1e-12)
            return -x * math.log2(x) - (1 - x) * math.log2(1 - x)

        if qber is None:
            secure_bits = 0
        else:
            leak_ec = 1.1 * h2(qber)
            fraction = 1.0 - h2(qber) - leak_ec
            fraction = max(0.0, fraction)
            secure_bits = int(num_sifted * fraction)

        # Key rate = secure_bits / run_time (bits per second)
        key_rate = secure_bits / self.run_time

        stats = {
            'pulses_sent': self.num_pulses,
            'detected': detected,
            'sifted': num_sifted,
            'qber': qber,
            'secure_bits': secure_bits,
            'key_rate_bps': key_rate,
        }
        if self.verbose:
            print("Simulation stats:")
            for k, v in stats.items():
                print(f"  {k}: {v}")

        return stats


# ---------- SeQUeNCe integration (best-effort) ----------
def run_sequence_topology_simulation(run_time, pulse_rate, distances):
    """Attempt to run using the Sequence library. If sequence isn't installed,
    ImportError will bubble up and caller will fallback.

    distances: dict of tuples: e.g. {
        ('Islamabad','Lahore'): 30000,
        ('Lahore','Karachi'): 90000
    }
    """
    try:
        from sequence.topology.topology import Topology
        from sequence.kernel.timeline import Timeline
        # Depending on Sequence version, imports may vary. We'll implement
        # a minimal topology that uses Sequence API patterns.
    except Exception as e:
        raise

    # Minimal Sequence-based implementation (high-level, may need adaptation)
    class NADRATopology(Topology):
        def __init__(self, name, timeline):
            super().__init__(name, timeline)
            self._node_objs = {}

        def add_node(self, name, memory_num=5):
            # attempt to import QKD node class; fallback to basic Node
            try:
                from sequence.topology.node import QKDNode
                node = QKDNode(name=name, timeline=self.timeline, memory_num=memory_num)
            except Exception:
                # Sequence versions vary; create a simple node object placeholder
                class SimpleNode:
                    def __init__(self, name, timeline, memory_num=5):
                        self.name = name
                        self.timeline = timeline
                        self.memory_num = memory_num
                node = SimpleNode(name, self.timeline, memory_num)

            self._node_objs[name] = node
            # register if topology has helper
            try:
                self.add_node_obj(node)
            except Exception:
                pass
            return node

        def add_fiber_link(self, a, b, distance_m, attenuation_db_per_km=DEFAULT_FIBER_LOSS_DB_PER_KM):
            # Sequence components vary; we will register link metadata for later analysis
            if 'links' not in self.__dict__:
                self.links = []
            self.links.append((a, b, distance_m, attenuation_db_per_km))

        def build(self):
            # In a full Sequence run you'd create channels and attach them.
            # Here we keep it simple and rely on stored metadata.
            return

        def get_qkd_key_rate(self):
            # Not implemented in this high-level wrapper. Return 0 to indicate placeholder.
            return 0

    # Create timeline and topology
    tl = Timeline(stop_time=run_time)
    topo = NADRATopology('NADRA_QKD', tl)

    # Add nodes
    topo.add_node('Islamabad_HQ')
    topo.add_node('Lahore_Node')
    topo.add_node('Karachi_Office')

    # Add links per distances mapping
    for (a, b), d in distances.items():
        topo.add_fiber_link(a, b, d)

    topo.build()
    tl.init()

    print("Running Sequence-based simulation (note: this requires Sequence library to do detailed physics)")
    tl.run()

    # Sequence simulation post-processing would go here. We'll attempt to ask the topology
    # for a key rate if implemented.
    key_rate = topo.get_qkd_key_rate()
    return {'key_rate_bps': key_rate}


# ---------- Visualization ----------

def visualize_network(distances, savefile=None):
    G = nx.Graph()
    for (a, b), d in distances.items():
        G.add_edge(a, b, distance_km=d / 1000.0)

    pos = nx.spring_layout(G, seed=42)
    plt.figure(figsize=(8, 4.5))
    nx.draw_networkx_nodes(G, pos, node_size=700)
    nx.draw_networkx_labels(G, pos)
    edge_labels = {(u, v): f"{d['distance_km']:.1f} km" for u, v, d in G.edges(data=True)}
    nx.draw_networkx_edges(G, pos)
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels)
    plt.title('NADRA QKD Network: Islamabad → Lahore → Karachi')
    plt.axis('off')
    if savefile:
        plt.savefig(savefile, bbox_inches='tight')
        print(f"Saved network visualization to {savefile}")
    plt.show()


# ---------- CLI and orchestration ----------

def main():
    parser = argparse.ArgumentParser(description='BB84 QKD Simulation (Sequence-aware with fallback)')
    parser.add_argument('--pulse-rate', type=float, default=DEFAULT_PULSE_RATE, help='Pulse rate (pulses/second)')
    parser.add_argument('--run-time', type=float, default=DEFAULT_RUN_TIME, help='Simulation run time (seconds)')
    parser.add_argument('--use-sequence', action='store_true', help='Attempt to run with Sequence library')
    parser.add_argument('--visualize', action='store_true', help='Show network topology visualization')
    args = parser.parse_args()

    # Define distances for multi-node network (meters)
    distances = {
        ('Islamabad_HQ', 'Lahore_Node'): 300e3,   # 300 km
        ('Lahore_Node', 'Karachi_Office'): 1160e3, # 1160 km (example long haul)
        # For convenience, if you want Islamabad->Karachi direct link too:
        ('Islamabad_HQ', 'Karachi_Office'): 1460e3,
    }

    if args.visualize:
        visualize_network(distances, savefile='nadra_qkd_network.png')

    if args.use_sequence:
        try:
            seq_stats = run_sequence_topology_simulation(args.run_time, args.pulse_rate, distances)
            print('Sequence-based run result:', seq_stats)
        except Exception as e:
            print('Sequence run failed (Sequence library likely missing or API mismatch):', e)
            print('Falling back to pure-Python Monte Carlo simulator...')
            args.use_sequence = False

    if not args.use_sequence:
        # We'll simulate a point-to-point link for each hop and report per-hop key rates.
        print('Running fallback Monte Carlo BB84 simulation (per hop)...')
        for (a, b), d in distances.items():
            print(f'-- Simulating hop: {a} <-> {b} (distance = {d/1000.0:.1f} km)')
            sim = SimpleBB84Simulator(distance_m=d,
                                      pulse_rate=args.pulse_rate,
                                      run_time=args.run_time,
                                      detection_eff=DEFAULT_DETECTION_EFFICIENCY,
                                      dark_count_rate=DEFAULT_DARK_COUNT_RATE,
                                      fiber_loss_db_per_km=DEFAULT_FIBER_LOSS_DB_PER_KM,
                                      depolarizing_error=0.01,
                                      verbose=False)
            stats = sim.run()
            print(f"   sifted bits = {stats['sifted']}, QBER = {stats['qber']}, key rate = {stats['key_rate_bps']:.3f} bps")

    print('\nDone.')


if __name__ == '__main__':
    main()
