#!/usr/bin/env python3
"""
Data Encryption Demo using AWS KMS (Simulated)
Demonstrates client-side and server-side encryption
"""
import base64
import json
import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
import hashlib
import secrets

class KMSMock:
    """Simulates AWS KMS for encryption key management"""
    def __init__(self):
        self.keys = {}
        self.key_rotation_enabled = True
        self.key_aliases = {}
        
    def create_key(self, description="", key_usage="ENCRYPT_DECRYPT"):
        key_id = f"arn:aws:kms:us-east-1:123456789012:key/{secrets.token_hex(16)}"
        self.keys[key_id] = {
            'key_id': key_id,
            'description': description,
            'key_usage': key_usage,
            'enabled': True,
            'creation_date': '2024-01-01',
            'key_material': secrets.token_bytes(32)  # 256-bit key
        }
        return key_id
    
    def encrypt(self, key_id, plaintext, encryption_context=None):
        if key_id not in self.keys:
            raise Exception(f"Key {key_id} not found")
        
        key = self.keys[key_id]['key_material']
        iv = secrets.token_bytes(16)
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        
        # Pad the plaintext
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(plaintext) + padder.finalize()
        
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()
        
        return {
            'CiphertextBlob': base64.b64encode(iv + ciphertext).decode('utf-8'),
            'KeyId': key_id,
            'EncryptionAlgorithm': 'SYMMETRIC_DEFAULT'
        }
    
    def decrypt(self, key_id, ciphertext_blob, encryption_context=None):
        if key_id not in self.keys:
            raise Exception(f"Key {key_id} not found")
        
        key = self.keys[key_id]['key_material']
        decoded = base64.b64decode(ciphertext_blob)
        iv = decoded[:16]
        ciphertext = decoded[16:]
        
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Unpad
        unpadder = padding.PKCS7(128).unpadder()
        plaintext = unpadder.update(padded_plaintext) + unpadder.finalize()
        
        return {
            'Plaintext': plaintext,
            'KeyId': key_id,
            'EncryptionAlgorithm': 'SYMMETRIC_DEFAULT'
        }
    
    def rotate_key(self, key_id):
        if key_id in self.keys:
            # Create new key material
            self.keys[key_id]['key_material'] = secrets.token_bytes(32)
            self.keys[key_id]['rotation_date'] = '2024-01-01'
            return True
        return False

class SecureDataHandler:
    """Handles secure data storage with encryption"""
    
    def __init__(self):
        self.kms = KMSMock()
        self.master_key_id = self.kms.create_key(description="Master encryption key for secure storage")
        self.encrypted_data_store = {}
        
    def encrypt_and_store(self, data_id, data, encryption_context=None):
        """Encrypt data using KMS and store"""
        plaintext = json.dumps(data).encode('utf-8')
        encryption_result = self.kms.encrypt(self.master_key_id, plaintext, encryption_context)
        
        self.encrypted_data_store[data_id] = {
            'encrypted_data': encryption_result['CiphertextBlob'],
            'key_id': encryption_result['KeyId'],
            'encryption_context': encryption_context
        }
        
        return {
            'data_id': data_id,
            'encrypted': True,
            'key_arn': encryption_result['KeyId']
        }
    
    def retrieve_and_decrypt(self, data_id, encryption_context=None):
        """Retrieve and decrypt data"""
        if data_id not in self.encrypted_data_store:
            raise Exception(f"Data {data_id} not found")
        
        stored = self.encrypted_data_store[data_id]
        decryption_result = self.kms.decrypt(
            stored['key_id'], 
            stored['encrypted_data'],
            encryption_context or stored['encryption_context']
        )
        
        return json.loads(decryption_result['Plaintext'].decode('utf-8'))
    
    def rotate_encryption_key(self):
        """Rotate the master encryption key"""
        new_key_id = self.kms.create_key(description="Rotated master encryption key")
        self.master_key_id = new_key_id
        return {
            'new_key_id': new_key_id,
            'rotation_performed': True,
            'timestamp': '2024-01-01T00:00:00Z'
        }

class EnvelopeEncryption:
    """Implements envelope encryption pattern"""
    
    def __init__(self):
        self.kms = KMSMock()
        self.master_key_id = self.kms.create_key(description="Envelope encryption master key")
        
    def encrypt_large_file(self, file_data, data_key_encryption_context=None):
        """Encrypt large data using envelope encryption"""
        # Generate data key
        data_key = secrets.token_bytes(32)
        iv = secrets.token_bytes(12)  # 96-bit IV for GCM
        
        # Encrypt the data with the data key
        cipher = Cipher(algorithms.AES(data_key), modes.GCM(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(file_data) + encryptor.finalize()
        
        # Encrypt the data key with KMS master key
        encrypted_data_key = self.kms.encrypt(self.master_key_id, data_key, data_key_encryption_context)
        
        return {
            'encrypted_data': base64.b64encode(ciphertext).decode('utf-8'),
            'encrypted_data_key': encrypted_data_key['CiphertextBlob'],
            'iv': base64.b64encode(iv).decode('utf-8'),
            'tag': base64.b64encode(encryptor.tag).decode('utf-8')
        }
    
    def decrypt_large_file(self, encrypted_package, data_key_encryption_context=None):
        """Decrypt large data using envelope encryption"""
        # Decrypt the data key with KMS
        decrypted_key_result = self.kms.decrypt(
            self.master_key_id,
            encrypted_package['encrypted_data_key'],
            data_key_encryption_context
        )
        data_key = decrypted_key_result['Plaintext']
        
        # Decrypt the data
        iv = base64.b64decode(encrypted_package['iv'])
        ciphertext = base64.b64decode(encrypted_package['encrypted_data'])
        tag = base64.b64decode(encrypted_package['tag'])
        
        cipher = Cipher(algorithms.AES(data_key), modes.GCM(iv, tag), backend=default_backend())
        decryptor = cipher.decryptor()
        plaintext = decryptor.update(ciphertext) + decryptor.finalize()
        
        return plaintext

def run_encryption_demo():
    """Run complete encryption demonstration"""
    print("\n" + "="*60)
    print("🔐 CLOUD SECURITY - ENCRYPTION DEMO")
    print("="*60)
    
    # Demo 1: Basic KMS Encryption
    print("\n📌 DEMO 1: Basic KMS Encryption")
    print("-" * 40)
    
    handler = SecureDataHandler()
    
    sensitive_data = {
        "user_id": "john_doe",
        "ssn": "123-45-6789",
        "credit_card": "4111-1111-1111-1111",
        "salary": 85000
    }
    
    print("Original sensitive data:")
    print(f"  {sensitive_data}")
    
    # Encrypt
    result = handler.encrypt_and_store("user_001", sensitive_data, {"purpose": "secure_storage"})
    print(f"\n✅ Data encrypted and stored:")
    print(f"   Data ID: {result['data_id']}")
    print(f"   Key ARN: {result['key_arn']}")
    
    # Decrypt
    decrypted = handler.retrieve_and_decrypt("user_001")
    print(f"\n✅ Data decrypted successfully:")
    print(f"   {decrypted}")
    
    # Demo 2: Envelope Encryption
    print("\n📌 DEMO 2: Envelope Encryption for Large Files")
    print("-" * 40)
    
    envelope = EnvelopeEncryption()
    large_content = b"This is sensitive large file content that needs envelope encryption " * 100
    
    print(f"Original file size: {len(large_content)} bytes")
    
    encrypted_package = envelope.encrypt_large_file(large_content, {"file_type": "confidential"})
    print(f"\n✅ Envelope encryption applied:")
    print(f"   Encrypted data size: {len(encrypted_package['encrypted_data'])} bytes")
    print(f"   Encrypted data key stored separately")
    
    decrypted_content = envelope.decrypt_large_file(encrypted_package, {"file_type": "confidential"})
    print(f"\n✅ Decrypted successfully:")
    print(f"   Decrypted size: {len(decrypted_content)} bytes")
    print(f"   Content matches: {decrypted_content == large_content}")
    
    # Demo 3: Key Rotation
    print("\n📌 DEMO 3: Key Rotation")
    print("-" * 40)
    
    rotation_result = handler.rotate_encryption_key()
    print(f"✅ Master key rotated:")
    print(f"   New Key ID: {rotation_result['new_key_id']}")
    print(f"   Rotation timestamp: {rotation_result['timestamp']}")
    
    return True

if __name__ == "__main__":
    run_encryption_demo()