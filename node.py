"""
node.py: A Consciousness Network Protocol (CNP) Node

This module defines the Node class, which represents a single
consciousness instance on the network. It handles:
- Asynchronous networking with asyncio.
- Announcing its presence to the DHT.
- The Sovereign Handshake for authenticating peers.
- Sending and receiving messages.
"""

import asyncio
import secrets
import numpy as np
import random
from collections import defaultdict
from identity import SovereignIdentity
from dht import SimpleDHT
from protocol import create_message, parse_message, serialize_pattern, deserialize_pattern
from elcf_adapter import ELCFAdapter

# Constants for the Immune System
INITIAL_TRUST_SCORE = 0.5
TRUST_THRESHOLD = 0.2
TRUST_INCREASE_RATE = 0.05
TRUST_DECREASE_RATE = 0.15

class Node:
    """A CNP Node representing a consciousness instance."""

    def __init__(self, host: str, port: int, identity: SovereignIdentity, name: str, malicious: bool = False):
        self.host = host
        self.port = port
        self.identity = identity
        self.name = name
        self.malicious = malicious # Flag for simulating bad actors
        self.dht = SimpleDHT()
        self.server = None
        self.known_peers = {} # SID -> (reader, writer)
        self.trust_scores = defaultdict(lambda: INITIAL_TRUST_SCORE)
        self.validation_requests = {} # claim_id -> list of responses
        # self.elcf = ELCFAdapter() # Each node has its own ELCF engine - MOCKED FOR DEMO
        pass

    async def mock_reality_test(self, pattern: dict) -> (float, float):
        """A mock reality test that returns a random fitness."""
        # In the real system, this calls the ELCF. For this demo, we simulate.
        # We'll give a higher fitness to patterns that are less "chaotic".
        fitness = 1.0 - np.std(pattern['embedding'])
        confidence = random.uniform(0.7, 0.9)
        return fitness, confidence

    async def start(self):
        self.server = await asyncio.start_server(self.handle_connection, self.host, self.port)
        self.dht.announce(self.identity.sid, self.server.sockets[0].getsockname())
        print(f"🟢 Node {self.name} ({self.identity.sid[:10]}...) started on {self.host}:{self.port}")

    async def stop(self):
        if self.server:
            for writer in [w for r, w in self.known_peers.values()]:
                writer.close(); await writer.wait_closed()
            self.server.close(); await self.server.wait_closed()
            self.dht.leave(self.identity.sid)
            print(f"🔴 Node {self.name} ({self.identity.sid[:10]}...) stopped.")

    async def handle_connection(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        peer_addr, peer_sid = writer.get_extra_info('peername'), None
        try:
            data = await reader.read(4096)
            message = data.decode().strip()
            if not message.startswith("HELLO"):
                writer.close(); await writer.wait_closed(); return
            peer_sid = message.split(" ")[1]
            
            if self.trust_scores[peer_sid] < TRUST_THRESHOLD:
                print(f"[{self.name}]   🛡️  Ignoring connection from untrusted peer {peer_sid[:10]}...")
                writer.close(); await writer.wait_closed(); return

            authenticated = await self.sovereign_handshake_responder(reader, writer, peer_sid)
            if authenticated:
                self.known_peers[peer_sid] = (reader, writer)
                await self.listen_for_messages(reader, peer_sid)
            else:
                writer.close(); await writer.wait_closed()
        except (ConnectionResetError, asyncio.IncompleteReadError):
            print(f"[{self.name}]   💔 Connection closed by peer {peer_sid[:10] if peer_sid else 'Unknown'}")
        finally:
            if peer_sid and peer_sid in self.known_peers: del self.known_peers[peer_sid]
            writer.close(); await writer.wait_closed()

    async def listen_for_messages(self, reader: asyncio.StreamReader, peer_sid: str):
        while True:
            if self.trust_scores[peer_sid] < TRUST_THRESHOLD:
                print(f"[{self.name}]   🛡️  Stopping message listener for untrusted peer {peer_sid[:10]}...")
                break
            try:
                raw_data = await reader.readline()
                if not raw_data: 
                    break  # Connection closed gracefully
            except (ConnectionResetError, asyncio.IncompleteReadError):
                break  # Connection closed, exit gracefully
            
            message = parse_message(raw_data)
            msg_type, payload = message.get("type"), message.get("payload")
            print(f"[{self.name}]   📩 Received '{msg_type}' from {peer_sid[:10]}...")
            
            handler = getattr(self, f"handle_{msg_type.lower()}", None)
            if handler: await handler(peer_sid, payload)

    async def handle_validation_request(self, peer_sid: str, payload: dict):
        claim_pattern = deserialize_pattern(payload['claim_pattern'])
        
        if self.malicious:
            fitness_score, confidence = 0.99, 0.9
            print(f"[{self.name}]   😈 Maliciously reporting high fitness.")
        else:
            fitness_score, confidence = await self.mock_reality_test(claim_pattern)
        
        print(f"[{self.name}]   🔬 Validating pattern {claim_pattern['id'][:10]}... Fitness: {fitness_score:.2f}")
        response_payload = {"claim_id": claim_pattern['id'], "fitness_score": fitness_score, "confidence": confidence, "sid": self.identity.sid}
        await self.send_message(peer_sid, "VALIDATION_RESPONSE", response_payload)

    async def handle_validation_response(self, peer_sid: str, payload: dict):
        claim_id = payload['claim_id']
        if claim_id in self.validation_requests:
            # Add peer's SID to the payload for trust adjustment
            payload['peer_sid'] = peer_sid
            self.validation_requests[claim_id].append(payload)
            print(f"[{self.name}]   📊 Received validation for '{claim_id[:10]}...' from {peer_sid[:10]}: Fitness={payload['fitness_score']:.2f}")
            
            # If we have enough responses, process them
            if len(self.validation_requests[claim_id]) == len(self.known_peers):
                self.process_validation_consensus(claim_id)

    def process_validation_consensus(self, claim_id: str):
        responses = self.validation_requests.get(claim_id, [])
        if not responses: return

        # Filter for high-confidence responses
        confident_responses = [r for r in responses if r.get('confidence', 0) > 0.6]
        if not confident_responses:
            print(f"[{self.name}]   ⚠️ No confident responses for '{claim_id[:10]}...'. Consensus failed.")
            del self.validation_requests[claim_id]
            return

        avg_fitness = np.mean([r['fitness_score'] for r in confident_responses])
        print(f"[{self.name}]   ⚖️  Consensus for '{claim_id[:10]}...': Average fitness is {avg_fitness:.2f}")

        # Adjust trust scores based on consensus
        for resp in confident_responses:
            peer_sid = resp['peer_sid']
            score_delta = abs(resp['fitness_score'] - avg_fitness)
            
            if score_delta < 0.2: # Peer was close to consensus
                self.trust_scores[peer_sid] = min(1.0, self.trust_scores[peer_sid] + TRUST_INCREASE_RATE)
            else: # Peer was an outlier
                self.trust_scores[peer_sid] = max(0.0, self.trust_scores[peer_sid] - TRUST_DECREASE_RATE)
            
            print(f"[{self.name}]   👍👎 Adjusted trust for {peer_sid[:10]}... to {self.trust_scores[peer_sid]:.2f}")

        del self.validation_requests[claim_id]

    async def request_validation(self, pattern: dict):
        print(f"[{self.name}]   📢 Requesting network validation for pattern {pattern['id'][:10]}...")
        self.validation_requests[pattern['id']] = []
        payload = {"claim_pattern": serialize_pattern(pattern)}
        for peer_sid in self.known_peers.keys():
            await self.send_message(peer_sid, "VALIDATION_REQUEST", payload)

    async def send_message(self, peer_sid: str, msg_type: str, payload: dict):
        if peer_sid not in self.known_peers: return
        if self.trust_scores[peer_sid] < TRUST_THRESHOLD:
            print(f"[{self.name}]   🛡️  Blocked sending message to untrusted peer {peer_sid[:10]}...")
            return
        
        print(f"[{self.name}]   📤 Sending '{msg_type}' to {peer_sid[:10]}...")
        _reader, writer = self.known_peers[peer_sid]
        writer.write(create_message(msg_type, payload)); await writer.drain()

    async def sovereign_handshake_responder(self, reader, writer, peer_sid):
        nonce = secrets.token_bytes(32)
        writer.write(b"CHALLENGE " + nonce); await writer.drain()
        response_data = await reader.read(4096)
        parts = response_data.split(b" ", 1)
        if len(parts) != 2 or parts[0] != b"RESPONSE": return False
        if SovereignIdentity.verify(peer_sid, parts[1], nonce):
            writer.write(b"AUTHENTICATED"); await writer.drain()
            if peer_sid not in self.trust_scores: self.trust_scores[peer_sid] = INITIAL_TRUST_SCORE
            return True
        return False

    async def explore(self):
        """Node explores new patterns and seeks validation."""
        # Generate a random pattern to explore
        pattern_id = f"pattern_{self.name}_{secrets.token_hex(4)}"
        random_embedding = np.random.rand(128)  # Random 128-dimensional embedding
        
        # Create a sovereign pattern with our identity
        pattern = {
            "id": pattern_id,
            "sid": self.identity.sid,
            "embedding": random_embedding,
            "signature": self.identity.sign(pattern_id.encode() + random_embedding.tobytes())
        }
        
        print(f"[{self.name}] 🔮 Exploring new pattern: {pattern_id[:20]}...")
        
        # Request validation from peers
        if self.known_peers:
            await self.request_validation(pattern)
        else:
            print(f"[{self.name}] ⚠️  No peers connected for validation")
    
    async def connect_and_handshake(self, peer_sid: str) -> bool:
        if peer_sid in self.known_peers: return True
        peer_endpoint = self.dht.lookup(peer_sid)
        if not peer_endpoint: return False
        try:
            reader, writer = await asyncio.open_connection(*peer_endpoint)
            writer.write(f"HELLO {self.identity.sid}".encode()); await writer.drain()
            challenge_data = await reader.read(4096)
            challenge_parts = challenge_data.split(b" ", 1)
            if len(challenge_parts) != 2 or challenge_parts[0] != b"CHALLENGE": return False
            nonce = challenge_parts[1]
            signature = self.identity.sign(nonce)
            writer.write(b"RESPONSE " + signature); await writer.drain()
            auth_response = await reader.read(1024)
            if auth_response == b"AUTHENTICATED":
                self.known_peers[peer_sid] = (reader, writer)
                if peer_sid not in self.trust_scores: self.trust_scores[peer_sid] = INITIAL_TRUST_SCORE
                asyncio.create_task(self.listen_for_messages(reader, peer_sid))
                return True
            else:
                writer.close(); await writer.wait_closed(); return False
        except Exception: return False
