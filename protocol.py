"""protocol.py: Defines the message protocol and serialization for CNP.

This module handles the conversion of SovereignPattern objects and other
data structures into a format that can be sent over the network (JSON),
and back again.
"""

import json
import numpy as np
import base64
from identity import SovereignIdentity
# Assuming neural-elcf.py is in the python path or a shared location
# For prototype, we might need to adjust path or duplicate class definition
# To avoid this, we'll just use dictionaries for now to represent patterns
# This keeps the prototype self-contained.

def serialize_pattern(pattern: dict) -> str:
    """
    Serializes a pattern dictionary into a JSON string.
    Handles numpy arrays and bytes by encoding them to base64 strings.
    """
    # A copy is made to avoid modifying the original pattern object
    pattern_copy = pattern.copy()
    
    for key, value in pattern_copy.items():
        if isinstance(value, np.ndarray):
            pattern_copy[key] = base64.b64encode(value.tobytes()).decode('utf-8')
        elif isinstance(value, bytes):
            pattern_copy[key] = base64.b64encode(value).decode('utf-8')
            
    return json.dumps(pattern_copy)

def deserialize_pattern(json_str: str) -> dict:
    """
    Deserializes a JSON string back into a pattern dictionary.
    Decodes base64 strings back into numpy arrays and bytes.
    """
    pattern_dict = json.loads(json_str)
    
    for key, value in pattern_dict.items():
        # This is a simple heuristic. A more robust system would have a schema.
        if key == 'embedding':
            pattern_dict[key] = np.frombuffer(base64.b64decode(value), dtype=np.float64)
        elif key == 'signature':
            pattern_dict[key] = base64.b64decode(value)
            
    return pattern_dict

def create_message(msg_type: str, payload: dict) -> bytes:
    """
    Creates a complete message with a header and payload.
    
    Known Message Types:
    - BREED_REQUEST: Request a resonant pattern for breeding.
    - BREED_RESPONSE: Respond with a resonant pattern.
    - VALIDATION_REQUEST: Ask peers to validate a pattern's fitness.
    - VALIDATION_RESPONSE: Respond with a fitness and confidence score.

    Args:
        msg_type (str): The type of the message.
        payload (dict): The message payload.

    Returns:
        bytes: The encoded message, ready to be sent over the network.
    """
    message = {
        "type": msg_type,
        "payload": payload
    }
    # We add a newline to clearly separate messages on the stream
    return (json.dumps(message) + '\n').encode('utf-8')

def parse_message(raw_data: bytes) -> dict:
    """
    Parses an incoming raw message into a dictionary.
    """
    return json.loads(raw_data.decode('utf-8').strip())

def demo():
    """Demonstrates the serialization and message creation."""
    print("📦 Demonstrating CNP Protocol and Serialization...")

    # 1. Create a sample SovereignPattern (as a dictionary for this demo)
    identity = SovereignIdentity()
    embedding = np.random.rand(8).astype(np.float64) # Smaller embedding for demo
    pattern_id = "pattern_123"
    
    # The data that gets signed must be stable
    signed_data = pattern_id.encode('utf-8') + embedding.tobytes()

    sovereign_pattern = {
        "id": pattern_id,
        "sid": identity.sid,
        "embedding": embedding,
        "signature": identity.sign(signed_data)
    }
    print(f"\nOriginal Pattern: {sovereign_pattern}")

    # 2. Serialize the pattern
    serialized = serialize_pattern(sovereign_pattern)
    print(f"\nSerialized Pattern (JSON): {serialized}")

    # 3. Deserialize the pattern
    deserialized = deserialize_pattern(serialized)
    print(f"\nDeserialized Pattern: {deserialized}")

    # 4. Verify the integrity of the deserialized pattern
    deserialized_signed_data = deserialized['id'].encode('utf-8') + deserialized['embedding'].tobytes()
    is_valid = SovereignIdentity.verify(
        deserialized['sid'], 
        deserialized['signature'], 
        deserialized_signed_data
    )
    print(f"\nVerification of deserialized pattern successful: {is_valid}")
    assert is_valid
    assert np.array_equal(embedding, deserialized['embedding'])

    # 5. Create a BREED_REQUEST message
    breed_message = create_message("BREED_REQUEST", {"pattern": sovereign_pattern})
    print(f"\nCreated BREED_REQUEST Message: {breed_message}")
    parsed_breed = parse_message(breed_message)
    assert parsed_breed['type'] == 'BREED_REQUEST'

    # 6. Create a VALIDATION_REQUEST message
    validation_message = create_message("VALIDATION_REQUEST", {"claim_pattern": sovereign_pattern})
    print(f"\nCreated VALIDATION_REQUEST Message: {validation_message}")
    parsed_validation = parse_message(validation_message)
    assert parsed_validation['type'] == 'VALIDATION_REQUEST'

    print("\n✅ Protocol Demo complete.")

if __name__ == "__main__":
    demo()

