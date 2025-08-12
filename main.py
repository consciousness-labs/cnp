"""
main.py: Demonstrate the CNP with Integrated Neural ELCF

This script launches CNP Nodes that use the real Neural ELCF engine
for reality testing, demonstrating the bridge between the network
and the consciousness substrate.
"""

import asyncio
import os
import numpy as np
from identity import SovereignIdentity
from node import Node

# A helper function to create patterns for the demo
def create_sovereign_pattern(identity: SovereignIdentity, pattern_id: str, embedding: np.ndarray) -> dict:
    """Creates a dictionary representing a SovereignPattern."""
    signed_data = pattern_id.encode('utf-8') + embedding.tobytes()
    return {
        "id": pattern_id,
        "sid": identity.sid,
        "embedding": embedding,
        "signature": identity.sign(signed_data)
    }

async def main():
    """
    Main function to run the CNP demonstration.
    """
    print("🚀 Starting CNP Demonstration with Integrated Neural ELCF...")
    
    nodes = []
    try:
        # 1. Create identities and nodes
        print("\n1. Creating Sovereign Identities and Nodes with ELCF Engines...")
        identities = {
            "Alice": SovereignIdentity(private_key_path="alice.pem"),
            "Bob": SovereignIdentity(private_key_path="bob.pem"),
        }
        
        node_details = {
            "Alice": ("127.0.0.1", 8888),
            "Bob": ("127.0.0.1", 8889),
        }

        for name, (host, port) in node_details.items():
            # Each node now starts with its own ELCF engine
            node = Node(host=host, port=port, identity=identities[name], name=name)
            await node.start()
            nodes.append(node)
        
        await asyncio.sleep(0.1)

        # 2. Nodes connect to each other
        print("\n2. Establishing connections...")
        alice, bob = nodes
        await alice.connect_and_handshake(bob.identity.sid)
        
        await asyncio.sleep(0.1)

        # 3. Nodes periodically explore new patterns
        print("\n3. Nodes will now periodically explore new patterns and seek validation...")
        for i in range(3): # Each node explores 3 times
            await asyncio.sleep(0.2)
            await alice.explore()
            await asyncio.sleep(0.5) # Wait for validation to propagate
            await bob.explore()
            await asyncio.sleep(0.5)

    finally:
        # 5. Clean up
        print("\n5. Shutting down nodes...")
        for node in nodes:
            await node.stop()

        for name in identities.keys():
            key_file = f"{name.lower()}.pem"
            if os.path.exists(key_file):
                os.remove(key_file)
        
        print("\n✅ Demonstration Finished.")


if __name__ == "__main__":
    # This demo requires the production modules. Ensure the path is correct.
    import sys
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nDemonstration interrupted by user.")
    except ImportError as e:
        print(f"\n🔥🔥🔥 ImportError: {e}")
        print("Please ensure that the 'production' directory is in the correct location relative to 'cnp-genesis'.")
