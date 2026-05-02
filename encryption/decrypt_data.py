#!/usr/bin/env python3
"""
Data Decryption Utility with Audit Logging
"""
import json
import base64
from datetime import datetime
from typing import Dict, Any
import hashlib

class AuditLogger:
    """Simulates CloudTrail for audit logging"""
    
    def __init__(self):
        self.audit_logs = []
    
    def log_access(self, user: str, action: str, resource: str, status: str, details: Dict = None):
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'user': user,
            'action': action,
            'resource': resource,
            'status': status,
            'details': details or {},
            'event_id': hashlib.sha256(f"{user}{action}{resource}{datetime.now()}".encode()).hexdigest()[:16]
        }
        self.audit_logs.append(log_entry)
        return log_entry
    
    def get_logs(self, user: str = None, action: str = None) -> list:
        logs = self.audit_logs
        if user:
            logs = [l for l in logs if l['user'] == user]
        if action:
            logs = [l for l in logs if l['action'] == action]
        return logs
    
    def generate_report(self) -> Dict:
        return {
            'total_access_events': len(self.audit_logs),
            'unique_users': list(set(l['user'] for l in self.audit_logs)),
            'actions_performed': list(set(l['action'] for l in self.audit_logs)),
            'recent_logs': self.audit_logs[-10:]
        }

class SecureDataAccess:
    """Manages secure access with MFA and audit logging"""
    
    def __init__(self):
        self.audit_logger = AuditLogger()
        self.mfa_enabled_users = set()
        self.access_policies = {}
    
    def enable_mfa(self, username: str):
        self.mfa_enabled_users.add(username)
        return {'user': username, 'mfa_enabled': True}
    
    def check_mfa(self, username: str, mfa_token: str = None) -> bool:
        if username in self.mfa_enabled_users:
            # Simulate MFA validation
            return mfa_token == "123456"
        return True
    
    def decrypt_with_audit(self, username: str, encrypted_data: Dict, mfa_token: str = None) -> Dict:
        """Decrypt data with full audit trail"""
        
        # Check MFA
        if not self.check_mfa(username, mfa_token):
            self.audit_logger.log_access(
                username, "DECRYPT", encrypted_data.get('data_id', 'unknown'),
                "FAILED_MFA_FAILURE"
            )
            raise Exception(f"MFA required for user {username}")
        
        # Check permissions (simulate IAM)
        if not self.has_permission(username, "decrypt"):
            self.audit_logger.log_access(
                username, "DECRYPT", encrypted_data.get('data_id', 'unknown'),
                "FAILED_UNAUTHORIZED"
            )
            raise Exception(f"User {username} doesn't have decrypt permissions")
        
        # Perform decryption (simulated)
        decryption_result = {
            'decrypted': True,
            'data': encrypted_data.get('mock_data', 'Sensitive information'),
            'timestamp': datetime.now().isoformat()
        }
        
        # Log successful access
        self.audit_logger.log_access(
            username, "DECRYPT", encrypted_data.get('data_id', 'unknown'),
            "SUCCESS",
            {'data_size': len(str(encrypted_data))}
        )
        
        return decryption_result
    
    def has_permission(self, username: str, action: str) -> bool:
        """Simulate IAM policy evaluation"""
        permissions = {
            'admin': ['encrypt', 'decrypt', 'rotate', 'delete'],
            'security': ['encrypt', 'decrypt', 'view_logs'],
            'analyst': ['decrypt', 'view_logs'],
            'readonly': ['view_logs']
        }
        
        # Get user role (simulated)
        role = self.access_policies.get(username, 'readonly')
        return action in permissions.get(role, [])
    
    def set_user_role(self, username: str, role: str):
        self.access_policies[username] = role
        return {'user': username, 'role': role}
    
    def run_audit_report(self) -> Dict:
        return self.audit_logger.generate_report()

def run_decryption_and_audit_demo():
    """Demonstrate decryption with audit logging"""
    print("\n" + "="*60)
    print("📊 CLOUD SECURITY - AUDIT & ACCESS CONTROL DEMO")
    print("="*60)
    
    access_manager = SecureDataAccess()
    
    # Setup users and roles
    print("\n📌 Setting up users with IAM roles:")
    print("-" * 40)
    access_manager.set_user_role("admin_user", "admin")
    access_manager.set_user_role("security_user", "security")
    access_manager.set_user_role("analyst_user", "analyst")
    access_manager.set_user_role("intern_user", "readonly")
    print("✅ Users configured with RBAC policies")
    
    # Enable MFA for admin
    access_manager.enable_mfa("admin_user")
    print("✅ MFA enabled for admin_user")
    
    # Test decryption attempts
    print("\n📌 Test decryption with different users:")
    print("-" * 40)
    
    test_data = {
        'data_id': 'confidential_report_001',
        'mock_data': 'Q2xvdWQgU2VjdXJpdHkgUmVwb3J0IDIwMjQ='
    }
    
    # Admin with MFA
    try:
        result = access_manager.decrypt_with_audit("admin_user", test_data, "123456")
        print("✅ admin_user: Decryption successful (with MFA)")
    except Exception as e:
        print(f"❌ admin_user: {e}")
    
    # Analyst (no MFA required for role)
    try:
        result = access_manager.decrypt_with_audit("analyst_user", test_data)
        print("✅ analyst_user: Decryption successful")
    except Exception as e:
        print(f"❌ analyst_user: {e}")
    
    # Intern (readonly - no decrypt permission)
    try:
        result = access_manager.decrypt_with_audit("intern_user", test_data)
        print("✅ intern_user: Decryption successful")
    except Exception as e:
        print(f"❌ intern_user: {e} - (Expected - no permission)")
    
    # Generate audit report
    print("\n📌 Audit Report:")
    print("-" * 40)
    audit_report = access_manager.run_audit_report()
    print(f"Total access events: {audit_report['total_access_events']}")
    print(f"Users with access attempts: {audit_report['unique_users']}")
    print(f"Actions performed: {audit_report['actions_performed']}")
    
    print("\n📋 Recent audit logs:")
    for log in audit_report['recent_logs']:
        print(f"  [{log['timestamp']}] {log['user']} - {log['action']} - {log['status']}")
    
    return True

if __name__ == "__main__":
    run_decryption_and_audit_demo()