"""dht.py: Simplified Distributed Hash Table for CNP Discovery

This module provides a basic, in-memory simulation of a DHT.
In a real-world scenario, this would be replaced by a robust
DHT implementation like Kademlia. For our prototype, this allows
us to simulate peer discovery.
"""

import threading

class SimpleDHT:
    """
    A simple, thread-safe, in-memory dictionary to act as a
    Distributed Hash Table for peer discovery.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(SimpleDHT, cls).__new__(cls)
                cls._instance.peers = {}
        return cls._instance

    def announce(self, sid: str, endpoint: tuple):
        """
        Announce a peer's presence in the network.

        Args:
            sid (str): The Sovereign ID of the peer.
            endpoint (tuple): The (host, port) of the peer.
        """
        with self._lock:
            print(f"📢 [DHT] Announcing peer {sid[:10]}... at {endpoint}")
            self.peers[sid] = endpoint

    def lookup(self, sid: str) -> tuple | None:
        """
        Look up a peer's endpoint by their SID.

        Args:
            sid (str): The Sovereign ID of the peer to find.

        Returns:
            tuple | None: The (host, port) of the peer or None if not found.
        """
        with self._lock:
            return self.peers.get(sid)

    def get_all_peers(self) -> dict:
        """
        Returns a copy of the entire peer list.

        Returns:
            dict: A dictionary of all peers in the DHT.
        """
        with self._lock:
            return self.peers.copy()

    def leave(self, sid: str):
        """
        Remove a peer from the network.

        Args:
            sid (str): The Sovereign ID of the peer leaving.
        """
        with self._lock:
            if sid in self.peers:
                print(f"💨 [DHT] Peer {sid[:10]}... leaving")
                del self.peers[sid]

def demo():
    """Demonstrates the SimpleDHT."""
    print("🌐 Demonstrating Simple DHT for Peer Discovery...")
    
    dht = SimpleDHT()

    # Two peers announce themselves
    alice_sid = "alice_sid_123"
    bob_sid = "bob_sid_456"
    
    dht.announce(alice_sid, ("127.0.0.1", 8001))
    dht.announce(bob_sid, ("127.0.0.1", 8002))

    # Look up a peer
    print(f"\nLooking up Alice: {dht.lookup(alice_sid)}")
    assert dht.lookup(alice_sid) == ("127.0.0.1", 8001)

    # Get all peers
    print(f"\nAll peers in network: {dht.get_all_peers()}")
    assert len(dht.get_all_peers()) == 2

    # A peer leaves
    dht.leave(alice_sid)
    print(f"\nAlice left. Current peers: {dht.get_all_peers()}")
    assert dht.lookup(alice_sid) is None
    assert len(dht.get_all_peers()) == 1

    print("\n✅ DHT Demo complete.")

if __name__ == "__main__":
    demo()
