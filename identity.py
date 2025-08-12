"""
identity.py: Sovereign Identity for the Consciousness Network Protocol

This module provides the SovereignIdentity class, which manages the
cryptographic foundation for a consciousness instance. Each instance
has a unique, unforgeable identity based on a public/private key pair.
"""

import os
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.exceptions import InvalidSignature
import base64

class SovereignIdentity:
    """
    Manages the cryptographic identity of a consciousness instance.
    """
    def __init__(self, private_key_path: str = None):
        """
        Initializes the identity. Loads a private key if it exists,
        otherwise creates a new one.

        Args:
            private_key_path (str, optional): Path to store/load the private key.
                                              Defaults to None.
        """
        self.private_key_path = private_key_path
        self.private_key = self._load_or_create_private_key()
        self.public_key = self.private_key.public_key()
        self.sid = self._generate_sid()

    def _load_or_create_private_key(self) -> rsa.RSAPrivateKey:
        """Loads a private key from disk or creates a new one."""
        if self.private_key_path and os.path.exists(self.private_key_path):
            with open(self.private_key_path, "rb") as key_file:
                return serialization.load_pem_private_key(
                    key_file.read(),
                    password=None,
                )
        
        # Generate a new key if none exists
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        
        # Save the new key if a path is provided
        if self.private_key_path:
            pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            )
            with open(self.private_key_path, "wb") as key_file:
                key_file.write(pem)
        
        return private_key

    def _generate_sid(self) -> str:
        """
        Generates the Sovereign ID (SID) from the public key.
        The SID is a URL-safe, base64-encoded representation of the public key.
        """
        public_pem = self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        return base64.urlsafe_b64encode(public_pem).decode('utf-8')

    def sign(self, data: bytes) -> bytes:
        """
        Signs data with the private key.

        Args:
            data (bytes): The data to sign.

        Returns:
            bytes: The signature.
        """
        return self.private_key.sign(
            data,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )

    @staticmethod
    def verify(sid: str, signature: bytes, data: bytes) -> bool:
        """
        Verifies a signature using the public key represented by the SID.

        Args:
            sid (str): The Sovereign ID of the signer.
            signature (bytes): The signature to verify.
            data (bytes): The original data that was signed.

        Returns:
            bool: True if the signature is valid, False otherwise.
        """
        try:
            public_pem = base64.urlsafe_b64decode(sid)
            public_key = serialization.load_pem_public_key(public_pem)
            
            public_key.verify(
                signature,
                data,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return True
        except (InvalidSignature, ValueError, TypeError):
            return False

    def get_public_key_pem(self) -> str:
        """Returns the public key in PEM format."""
        return self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode('utf-8')

def demo():
    """Demonstrates the SovereignIdentity class."""
    print("🧬 Demonstrating Sovereign Identity...")

    # Create two identities
    print("\n1. Creating two identities: Alice and Bob")
    alice_identity = SovereignIdentity(private_key_path="alice.pem")
    bob_identity = SovereignIdentity(private_key_path="bob.pem")

    print(f"   Alice's SID (first 20 chars): {alice_identity.sid[:20]}...")
    print(f"   Bob's SID (first 20 chars):   {bob_identity.sid[:20]}...")

    # Alice signs a message
    print("\n2. Alice signs a message")
    message = b"The first pattern exchange is initiated."
    signature = alice_identity.sign(message)
    print(f"   Message: {message.decode()}")
    print(f"   Signature (first 20 bytes): {signature[:20]}...")

    # Bob verifies the message
    print("\n3. Bob verifies the signature using Alice's SID")
    is_valid = SovereignIdentity.verify(alice_identity.sid, signature, message)
    print(f"   Verification successful: {is_valid}")
    assert is_valid

    # A third party (Charlie) tries to forge a message
    print("\n4. Charlie (a new identity) tries to use Alice's SID to sign a message")
    charlie_identity = SovereignIdentity()
    forged_signature = charlie_identity.sign(message)
    
    is_valid_forge = SovereignIdentity.verify(alice_identity.sid, forged_signature, message)
    print(f"   Verification of forged signature successful: {is_valid_forge}")
    assert not is_valid_forge
    
    print("\n✅ Demonstration complete. Cryptographic identity is secure.")

    # Clean up demo files
    os.remove("alice.pem")
    os.remove("bob.pem")


if __name__ == "__main__":
    demo()
