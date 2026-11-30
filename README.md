# CCN Quantum Network

Simulations comparing a quantum key distribution (QKD) network with classical encryption for a secure link between Islamabad, Lahore and Karachi. Built as a group project for the Computer Communication Networks (CCN) course at NED University.

## What's inside

**`simulations/`**
- `BB84_QKD_Simulation.py`: BB84 QKD over a 3-city fiber network. It runs on the [SeQUeNCe](https://github.com/sequence-toolbox/SeQUeNCe) quantum network simulator when installed, and falls back to a photon-by-photon Monte Carlo model otherwise. It reports sifted key, error rate and key rate.
- `Classical_NADRA_Communication_Simulation(RSA+AES).py`: the classical baseline. Each node has an RSA-2048 key pair, every message gets a fresh AES session key, and latency and packet loss are simulated.
- `dark_count_timebin(test).py`: time-bin BB84 with Cascade error correction, to test how detector dark counts affect the key.

**`scripts/`**: feasibility studies on a 10-node HQ, relay and branch topology (200 runs each)
- `routing_algorithms.py`: Shortest Path vs Max Fidelity vs Trust-Aware routing
- `scheduling_algorithms.py`: FCFS vs Priority scheduling of entanglement requests
- `memory_allocation.py`: Static vs Demand-Proportional quantum memory allocation
- `full_simulation.py`: all three combined, written to CSV
- `visualize_*.py`: plots of the topology, routes and metrics

## Run it

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install numpy pandas matplotlib seaborn networkx pycryptodome sequence
python simulations/BB84_QKD_Simulation.py
python scripts/full_simulation.py
```

## Tech

Python · SeQUeNCe · NetworkX · NumPy · pandas · Matplotlib / Seaborn · PyCryptodome (RSA, AES)
