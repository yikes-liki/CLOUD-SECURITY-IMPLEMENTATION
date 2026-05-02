#!/usr/bin/env python3
"""
Automated Key Rotation and Secret Management
"""
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List
import secrets

class KeyRotationManager:
    """Manages automatic rotation of encryption keys"""
    
    def __init__(self):
        self.keys = {}
        self.rotation_history = []
        self.rotation_policy = {
            'max_age_days': 90,
            'grace_period_days': 7,
            'auto_rotate': True,
            'notification_enabled': True
        }
    
    def create_key(self, key_id: str, purpose: str) -> Dict:
        """Create a new key with metadata"""
        key = {
            'key_id': key_id,
            'purpose': purpose,
            'created_at': datetime.now(),
            'last_rotated': datetime.now(),
            'rotation_due': datetime.now() + timedelta(days=self.rotation_policy['max_age_days']),
            'version': 1,
            'active': True,
            'key_material': secrets.token_bytes(32),
            'usage_count': 0
        }
        self.keys[key_id] = key
        return key
    
    def get_key(self, key_id: str) -> Dict:
        """Get key with usage tracking"""
        if key_id not in self.keys:
            raise Exception(f"Key {key_id} not found")
        
        key = self.keys[key_id]
        key['usage_count'] += 1
        return key
    
    def rotate_key(self, key_id: str) -> Dict:
        """Rotate an existing key"""
        if key_id not in self.keys:
            raise Exception(f"Key {key_id} not found")
        
        old_key = self.keys[key_id]
        
        # Create new key version
        new_key = {
            'key_id': key_id,
            'purpose': old_key['purpose'],
            'created_at': datetime.now(),
            'last_rotated': datetime.now(),
            'rotation_due': datetime.now() + timedelta(days=self.rotation_policy['max_age_days']),
            'version': old_key['version'] + 1,
            'active': True,
            'key_material': secrets.token_bytes(32),
            'usage_count': 0,
            'previous_version': old_key['version']
        }
        
        # Archive old key
        old_key['active'] = False
        old_key['archived_at'] = datetime.now()
        
        # Replace with new key
        self.keys[key_id] = new_key
        
        # Log rotation
        self.rotation_history.append({
            'key_id': key_id,
            'old_version': old_key['version'],
            'new_version': new_key['version'],
            'rotated_at': datetime.now(),
            'reason': 'Scheduled rotation'
        })
        
        return new_key
    
    def check_rotation_needed(self) -> List[Dict]:
        """Check which keys need rotation"""
        now = datetime.now()
        keys_to_rotate = []
        
        for key_id, key in self.keys.items():
            if key['active'] and key['rotation_due'] <= now:
                keys_to_rotate.append({
                    'key_id': key_id,
                    'age_days': (now - key['created_at']).days,
                    'due_date': key['rotation_due'].isoformat()
                })
        
        return keys_to_rotate
    
    def auto_rotate_keys(self) -> Dict:
        """Automatically rotate keys that are due"""
        if not self.rotation_policy['auto_rotate']:
            return {'status': 'disabled', 'keys_rotated': 0}
        
        keys_to_rotate = self.check_rotation_needed()
        rotated = []
        
        for key_info in keys_to_rotate:
            try:
                new_key = self.rotate_key(key_info['key_id'])
                rotated.append({
                    'key_id': key_info['key_id'],
                    'new_version': new_key['version'],
                    'status': 'success'
                })
            except Exception as e:
                rotated.append({
                    'key_id': key_info['key_id'],
                    'status': 'failed',
                    'error': str(e)
                })
        
        return {
            'status': 'completed',
            'keys_rotated': len(rotated),
            'rotations': rotated,
            'timestamp': datetime.now().isoformat()
        }
    
    def get_rotation_report(self) -> Dict:
        """Generate key rotation compliance report"""
        now = datetime.now()
        active_keys = [k for k in self.keys.values() if k['active']]
        
        return {
            'total_keys': len(self.keys),
            'active_keys': len(active_keys),
            'keys_due_for_rotation': len(self.check_rotation_needed()),
            'rotations_performed': len(self.rotation_history),
            'average_key_age_days': sum((now - k['created_at']).days for k in active_keys) / len(active_keys) if active_keys else 0,
            'policy_compliance': {
                'max_age_days': self.rotation_policy['max_age_days'],
                'auto_rotate_enabled': self.rotation_policy['auto_rotate'],
                'compliant_keys': len([k for k in active_keys if k['rotation_due'] > now])
            },
            'recent_rotations': self.rotation_history[-5:] if self.rotation_history else []
        }

class SecretManager:
    """Simulates AWS Secrets Manager for secure credential storage"""
    
    def __init__(self, key_manager: KeyRotationManager):
        self.key_manager = key_manager
        self.secrets = {}
        self.access_logs = []
    
    def store_secret(self, secret_name: str, secret_value: str, auto_rotate: bool = True) -> Dict:
        """Store a secret with encryption"""
        # Create a key for this secret
        key_id = f"secret-{secret_name}"
        self.key_manager.create_key(key_id, f"Encryption for {secret_name}")
        
        # Encrypt the secret (simplified)
        encrypted_secret = self._encrypt(secret_value, key_id)
        
        self.secrets[secret_name] = {
            'encrypted_value': encrypted_secret,
            'key_id': key_id,
            'created_at': datetime.now(),
            'last_accessed': None,
            'version': 1,
            'auto_rotate': auto_rotate
        }
        
        return {
            'secret_name': secret_name,
            'version': 1,
            'created_at': datetime.now().isoformat()
        }
    
    def get_secret(self, secret_name: str) -> str:
        """Retrieve a secret with audit logging"""
        if secret_name not in self.secrets:
            raise Exception(f"Secret {secret_name} not found")
        
        secret = self.secrets[secret_name]
        secret['last_accessed'] = datetime.now()
        
        # Log access
        self.access_logs.append({
            'secret_name': secret_name,
            'accessed_at': datetime.now(),
            'version': secret['version']
        })
        
        # Decrypt and return
        return self._decrypt(secret['encrypted_value'], secret['key_id'])
    
    def rotate_secret(self, secret_name: str, new_value: str) -> Dict:
        """Rotate a secret with key rotation"""
        if secret_name not in self.secrets:
            raise Exception(f"Secret {secret_name} not found")
        
        secret = self.secrets[secret_name]
        
        # Rotate the encryption key
        self.key_manager.rotate_key(secret['key_id'])
        
        # Encrypt with new key
        encrypted_new = self._encrypt(new_value, secret['key_id'])
        
        # Update secret
        secret['encrypted_value'] = encrypted_new
        secret['version'] += 1
        secret['last_rotated'] = datetime.now()
        
        return {
            'secret_name': secret_name,
            'new_version': secret['version'],
            'rotated_at': datetime.now().isoformat()
        }
    
    def _encrypt(self, plaintext: str, key_id: str) -> str:
        """Simplified encryption for demo"""
        key = self.key_manager.get_key(key_id)
        # Simple XOR for demo (real implementation would use proper encryption)
        key_material = key['key_material'][:len(plaintext)]
        encrypted = bytes([ord(c) ^ key_material[i] for i, c in enumerate(plaintext)])
        return encrypted.hex()
    
    def _decrypt(self, ciphertext_hex: str, key_id: str) -> str:
        """Simplified decryption for demo"""
        key = self.key_manager.get_key(key_id)
        ciphertext = bytes.fromhex(ciphertext_hex)
        key_material = key['key_material'][:len(ciphertext)]
        plaintext = bytes([ciphertext[i] ^ key_material[i] for i in range(len(ciphertext))])
        return plaintext.decode('utf-8')
    
    def get_secrets_report(self) -> Dict:
        """Generate secrets management report"""
        return {
            'total_secrets': len(self.secrets),
            'total_accesses': len(self.access_logs),
            'secrets_with_auto_rotate': len([s for s in self.secrets.values() if s['auto_rotate']]),
            'recent_accesses': self.access_logs[-10:] if self.access_logs else [],
            'key_rotation_status': self.key_manager.get_rotation_report()
        }

def run_key_rotation_demo():
    """Demonstrate automatic key rotation"""
    print("\n" + "="*60)
    print("🔄 KEY ROTATION & SECRET MANAGEMENT DEMO")
    print("="*60)
    
    # Initialize
    key_manager = KeyRotationManager()
    secret_manager = SecretManager(key_manager)
    
    # Create some keys
    print("\n📌 Creating encryption keys and secrets...")
    key_manager.create_key("master-key-prod", "Production data encryption")
    key_manager.create_key("master-key-dev", "Development data encryption")
    
    # Store secrets
    secret_manager.store_secret("db-password", "SuperSecretPassword123!")
    secret_manager.store_secret("api-key", "abc123-def456-ghi789")
    secret_manager.store_secret("jwt-secret", "very-long-jwt-secret-key-here")
    
    print(f"✅ Created {len(key_manager.keys)} keys and {len(secret_manager.secrets)} secrets")
    
    # Retrieve a secret
    print("\n📌 Retrieving secret with audit logging...")
    db_password = secret_manager.get_secret("db-password")
    print(f"✅ Retrieved secret: db-password = {db_password}")
    
    # Check keys due for rotation
    print("\n📌 Checking key rotation status...")
    rotation_report = key_manager.get_rotation_report()
    print(f"Active keys: {rotation_report['active_keys']}")
    print(f"Keys due for rotation: {rotation_report['keys_due_for_rotation']}")
    print(f"Policy compliance: {rotation_report['policy_compliance']['compliant_keys']}/{rotation_report['active_keys']} keys compliant")
    
    # Simulate key aging
    print("\n📌 Simulating key aging (forcing rotation check)...")
    # Manually set a key's creation date to 100 days ago
    old_key = key_manager.keys.get("master-key-prod")
    if old_key:
        old_key['created_at'] = datetime.now() - timedelta(days=100)
        old_key['rotation_due'] = datetime.now() - timedelta(days=10)
    
    # Auto-rotate keys
    print("\n📌 Running automatic key rotation...")
    rotation_result = key_manager.auto_rotate_keys()
    print(f"Keys rotated: {rotation_result['keys_rotated']}")
    
    # Rotate a specific secret
    print("\n📌 Rotating secret...")
    rotation_result = secret_manager.rotate_secret("api-key", "new-api-key-xyz789")
    print(f"Secret rotated to version {rotation_result['new_version']}")
    
    # Generate final report
    print("\n📌 Final Key Rotation Report:")
    print("-" * 40)
    final_report = key_manager.get_rotation_report()
    print(json.dumps(final_report, indent=2, default=str))
    
    print("\n📌 Secrets Management Report:")
    print("-" * 40)
    secrets_report = secret_manager.get_secrets_report()
    print(json.dumps(secrets_report, indent=2, default=str))
    
    return True

if __name__ == "__main__":
    run_key_rotation_demo()