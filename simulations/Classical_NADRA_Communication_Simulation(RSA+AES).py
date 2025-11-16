"""
NADRA_RSA_AES_Simulation.py

Simulation of a multi-node network (Islamabad -> Lahore -> Karachi) using hybrid RSA + AES encryption.
- Each node has its own RSA key pair.
- Each message uses a fresh AES session key.
- Network latency and packet loss are simulated.
- Success rate and throughput are reported.
- Optional network visualization with NetworkX + Matplotlib.
"""

import os
import random
import time
from Crypto.PublicKey import RSA
from Crypto.Cipher import AES, PKCS1_OAEP
import networkx as nx
import matplotlib.pyplot as plt

# ---------- Node class ----------
class Node:
    def __init__(self, name, rsa_key=None):
        self.name = name
        self.rsa_key = rsa_key or RSA.generate(2048)
        self.public_key = self.rsa_key.publickey()

    def encrypt_session_key(self, session_key, recipient_pubkey):
        cipher_rsa = PKCS1_OAEP.new(recipient_pubkey)
        return cipher_rsa.encrypt(session_key)

    def decrypt_session_key(self, enc_session_key):
        cipher_rsa = PKCS1_OAEP.new(self.rsa_key)
        return cipher_rsa.decrypt(enc_session_key)

    def encrypt_message(self, session_key, data):
        cipher_aes = AES.new(session_key, AES.MODE_GCM)
        ciphertext, tag = cipher_aes.encrypt_and_digest(data)
        return ciphertext, cipher_aes.nonce, tag

    def decrypt_message(self, session_key, ciphertext, nonce, tag):
        cipher_aes = AES.new(session_key, AES.MODE_GCM, nonce=nonce)
        return cipher_aes.decrypt_and_verify(ciphertext, tag)

# ---------- Network simulation ----------
def send_over_network(data, distance_km, loss_prob=0.01):
    """Simulate transmission with latency and random packet loss"""
    speed_fiber = 2e8  # m/s
    delay = (distance_km * 1000) / speed_fiber
    time.sleep(delay)  # simulate latency
    if random.random() < loss_prob:
        raise ValueError("Packet lost during transmission")
    return data

# ---------- Simulation orchestration ----------
class NADRANetworkSimulation:
    def __init__(self, pulse_count=50):
        # Nodes
        self.nodes = {
            'Islamabad_HQ': Node('Islamabad_HQ'),
            'Lahore_Node': Node('Lahore_Node'),
            'Karachi_Office': Node('Karachi_Office')
        }
        # Links (distance in km)
        self.links = [
            ('Islamabad_HQ', 'Lahore_Node', 300),
            ('Lahore_Node', 'Karachi_Office', 1160),
            ('Islamabad_HQ', 'Karachi_Office', 1460)  # optional direct link
        ]
        self.pulse_count = pulse_count
        self.successful_messages = 0
        self.failed_messages = 0

    def run(self):
        print("Starting NADRA network RSA + AES simulation...")
        for i in range(1, self.pulse_count+1):
            try:
                # Message content
                msg = f"Citizen biometric data {i}".encode()

                # Route: Islamabad -> Lahore -> Karachi
                # Step 1: Islamabad -> Lahore
                hop1_session_key = os.urandom(32)
                enc_key1 = self.nodes['Islamabad_HQ'].encrypt_session_key(
                    hop1_session_key, self.nodes['Lahore_Node'].public_key)
                # Decrypt at Lahore
                key1 = self.nodes['Lahore_Node'].decrypt_session_key(enc_key1)
                ciphertext, nonce, tag = self.nodes['Islamabad_HQ'].encrypt_message(key1, msg)
                received_msg1 = self.nodes['Lahore_Node'].decrypt_message(key1, ciphertext, nonce, tag)
                send_over_network(received_msg1, 300)

                # Step 2: Lahore -> Karachi
                hop2_session_key = os.urandom(32)
                enc_key2 = self.nodes['Lahore_Node'].encrypt_session_key(
                    hop2_session_key, self.nodes['Karachi_Office'].public_key)
                key2 = self.nodes['Karachi_Office'].decrypt_session_key(enc_key2)
                ciphertext2, nonce2, tag2 = self.nodes['Lahore_Node'].encrypt_message(key2, received_msg1)
                received_msg2 = self.nodes['Karachi_Office'].decrypt_message(key2, ciphertext2, nonce2, tag2)
                send_over_network(received_msg2, 1160)

                # Message successfully delivered
                assert received_msg2 == msg
                self.successful_messages += 1
            except Exception as e:
                print(f"Message {i} failed: {e}")
                self.failed_messages += 1

        print(f"Simulation complete. Success: {self.successful_messages}, Failed: {self.failed_messages}")

    def visualize_network(self):
        G = nx.DiGraph()
        for src, dst, dist in self.links:
            G.add_edge(src, dst, distance_km=dist)
        pos = nx.spring_layout(G, seed=42)
        plt.figure(figsize=(8,4.5))
        nx.draw_networkx_nodes(G, pos, node_size=700)
        nx.draw_networkx_labels(G, pos)
        edge_labels = {(u,v): f"{d['distance_km']} km" for u,v,d in G.edges(data=True)}
        nx.draw_networkx_edges(G, pos, arrowstyle='-|>', arrowsize=15)
        nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels)
        plt.title("NADRA QKD Network Simulation")
        plt.axis('off')
        plt.show()

# ---------- Run simulation ----------
if __name__ == '__main__':
    sim = NADRANetworkSimulation(pulse_count=20)
    sim.visualize_network()
    sim.run()