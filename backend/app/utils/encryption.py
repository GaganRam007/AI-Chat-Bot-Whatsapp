"""
Encryption utilities for sensitive data at rest.

Uses Fernet (AES-128-GCM) for symmetric encryption.
"""
from __future__ import annotations

import base64
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class SecretEncryption:
    """
    Handles encryption/decryption of sensitive secrets at rest.
    
    Uses a master key derived from an environment variable to encrypt
    individual secrets before storing in database.
    """
    
    def __init__(self, master_key: str):
        """
        Initialize with master key.
        
        Args:
            master_key: Base64-encoded master key (32 bytes after decoding)
                        or a passphrase from which to derive the key
        """
        if len(master_key) == 44 and master_key.endswith('='):
            # Assume it's already a base64-encoded 32-byte key
            self._fernet = Fernet(master_key.encode())
        else:
            # Derive key from passphrase using PBKDF2
            self._fernet = self._derive_fernet(master_key)
    
    @staticmethod
    def _derive_fernet(passphrase: str) -> Fernet:
        """Derive Fernet key from passphrase."""
        # Use a fixed salt for deterministic key derivation
        # In production, consider storing salt per-secret or using a KMS
        salt = b"shop-automation-salt-v1"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(passphrase.encode()))
        return Fernet(key)
    
    @classmethod
    def generate_master_key(cls) -> str:
        """Generate a new master key (base64-encoded)."""
        return Fernet.generate_key().decode()
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt a plaintext string.
        
        Args:
            plaintext: String to encrypt
            
        Returns:
            Base64-encoded ciphertext
        """
        if not plaintext:
            return ""
        token = self._fernet.encrypt(plaintext.encode())
        return token.decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """
        Decrypt a ciphertext string.
        
        Args:
            ciphertext: Base64-encoded ciphertext
            
        Returns:
            Decrypted plaintext string
        """
        if not ciphertext:
            return ""
        try:
            token = self._fernet.decrypt(ciphertext.encode())
            return token.decode()
        except Exception:
            # If decryption fails, return empty string (don't leak info)
            return ""


# Global instance (initialized on startup)
_encryption: SecretEncryption | None = None


def init_encryption(master_key: str) -> None:
    """Initialize global encryption instance."""
    global _encryption
    _encryption = SecretEncryption(master_key)


def get_encryption() -> SecretEncryption:
    """Get global encryption instance."""
    if _encryption is None:
        raise RuntimeError("Encryption not initialized. Call init_encryption() first.")
    return _encryption


def encrypt_secret(plaintext: str) -> str:
    """Convenience function to encrypt a secret."""
    return get_encryption().encrypt(plaintext)


def decrypt_secret(ciphertext: str) -> str:
    """Convenience function to decrypt a secret."""
    return get_encryption().decrypt(ciphertext)