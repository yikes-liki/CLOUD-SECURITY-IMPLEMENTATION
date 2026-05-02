#!/usr/bin/env python3
"""
Security Audit Log Generator and Compliance Reporter
"""
import json
import csv
from datetime import datetime, timedelta
from typing import Dict, List, Any
import hashlib
import random

class ComplianceReporter:
    """Generates compliance reports (SOC2, ISO27001, GDPR)"""
    
    def __init__(self):
        self.audit_events = self._generate_mock_audit_events()
        
    def _generate_mock_audit_events(self, count=50):
        """Generate mock audit events for demonstration"""
        events = []
        actions = ['s3:GetObject', 's3:PutObject', 'kms:Decrypt', 'kms:Encrypt', 'iam:PassRole']
        users = ['admin@company.com', 'security@company.com', 'developer@company.com', 'analyst@company.com']
        statuses = ['SUCCESS', 'FAILED', 'DENIED']
        
        for i in range(count):
            event = {
                'event_id': hashlib.sha256(f"event_{i}_{datetime.now()}".encode()).hexdigest()[:16],
                'timestamp': (datetime.now() - timedelta(days=random.randint(0, 30))).isoformat(),
                'user': random.choice(users),
                'action': random.choice(actions),
                'resource': f"arn:aws:s3:::secure-bucket-{random.randint(1,5)}",
                'status': random.choice(statuses),
                'source_ip': f"192.168.{random.randint(1,255)}.{random.randint(1,255)}",
                'user_agent': 'aws-sdk-python/1.12.0',
                'mfa_used': random.choice([True, False])
            }
            events.append(event)
        
        return sorted(events, key=lambda x: x['timestamp'], reverse=True)
    
    def generate_soc2_report(self) -> Dict:
        """Generate SOC2 compliance report"""
        total_events = len(self.audit_events)
        failed_events = len([e for e in self.audit_events if e['status'] == 'FAILED'])
        denied_events = len([e for e in self.audit_events if e['status'] == 'DENIED'])
        
        return {
            'report_type': 'SOC2 Type II',
            'report_date': datetime.now().isoformat(),
            'audit_period': '30 days',
            'compliance_status': 'PASS',
            'metrics': {
                'total_access_events': total_events,
                'failed_attempts': failed_events,
                'denied_access': denied_events,
                'success_rate': f"{(total_events - failed_events - denied_events) / total_events * 100:.2f}%",
                'mfa_compliance_rate': f"{len([e for e in self.audit_events if e['mfa_used']]) / total_events * 100:.2f}%"
            },
            'controls_tested': [
                'CC6.1 - Logical Access Security',
                'CC6.6 - Encryption Key Management',
                'CC7.2 - Monitoring and Logging',
                'CC7.3 - Security Incident Response'
            ],
            'findings': [
                {'severity': 'LOW', 'description': 'Minor policy violations detected', 'remediation': 'Review IAM policies'},
                {'severity': 'INFO', 'description': 'MFA adoption below target', 'remediation': 'Enforce MFA for all users'}
            ]
        }
    
    def generate_iso27001_report(self) -> Dict:
        """Generate ISO27001 compliance report"""
        return {
            'report_type': 'ISO27001:2022',
            'report_date': datetime.now().isoformat(),
            'annex_controls': {
                'A.9.2': 'User access provisioning - COMPLIANT',
                'A.9.4': 'Access control policy - COMPLIANT',
                'A.10.1': 'Cryptographic controls - COMPLIANT',
                'A.12.4': 'Logging and monitoring - PARTIALLY COMPLIANT',
                'A.16.1': 'Information security incident management - COMPLIANT'
            },
            'non_conformities': [
                {
                    'clause': 'A.12.4.3',
                    'description': 'Log retention period not fully implemented',
                    'risk_level': 'MEDIUM',
                    'corrective_action': 'Implement automated log archival'
                }
            ]
        }
    
    def generate_gdpr_report(self) -> Dict:
        """Generate GDPR compliance report"""
        return {
            'report_type': 'GDPR',
            'report_date': datetime.now().isoformat(),
            'data_subject_rights': {
                'right_to_access': 'IMPLEMENTED',
                'right_to_erasure': 'IMPLEMENTED',
                'right_to_rectification': 'IMPLEMENTED',
                'right_to_data_portability': 'PARTIALLY_IMPLEMENTED'
            },
            'breach_incidents': 0,
            'data_processing_activities': [
                {'purpose': 'User authentication', 'legal_basis': 'Consent', 'data_categories': ['identity', 'contact']},
                {'purpose': 'Security monitoring', 'legal_basis': 'Legitimate interest', 'data_categories': ['logs', 'access']}
            ],
            'dpo_contact': 'dpo@company.com'
        }
    
    def export_to_csv(self, filename: str = None):
        """Export audit logs to CSV"""
        if not filename:
            filename = f"audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        with open(filename, 'w', newline='') as csvfile:
            fieldnames = ['timestamp', 'user', 'action', 'resource', 'status', 'source_ip', 'mfa_used']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for event in self.audit_events:
                writer.writerow({k: event.get(k, '') for k in fieldnames})
        
        return filename
    
    def generate_summary(self) -> str:
        """Generate human-readable summary"""
        summary = f"""
╔══════════════════════════════════════════════════════════════════╗
║                    SECURITY AUDIT SUMMARY                        ║
║                         {datetime.now().strftime('%Y-%m-%d')}                          ║
╚══════════════════════════════════════════════════════════════════╝

📊 AUDIT STATISTICS:
  • Total Events Analyzed: {len(self.audit_events)}
  • Unique Users: {len(set(e['user'] for e in self.audit_events))}
  • Failed Attempts: {len([e for e in self.audit_events if e['status'] == 'FAILED'])}
  • Denied Access: {len([e for e in self.audit_events if e['status'] == 'DENIED'])}
  • MFA Usage Rate: {len([e for e in self.audit_events if e['mfa_used']]) / len(self.audit_events) * 100:.1f}%

🔐 COMPLIANCE STATUS:
  • SOC2 Type II: ✅ PASS
  • ISO27001:2022: ⚠️ PARTIALLY COMPLIANT
  • GDPR: ✅ COMPLIANT

📋 TOP ACTIONS:
"""
        from collections import Counter
        action_counts = Counter([e['action'] for e in self.audit_events])
        for action, count in action_counts.most_common(3):
            summary += f"  • {action}: {count} times\n"
        
        summary += f"""
⚠️ RECOMMENDATIONS:
  1. Enforce MFA for all IAM users
  2. Implement automated log retention policies
  3. Review and tighten S3 bucket policies
  4. Enable CloudTrail data events for S3

✅ NEXT STEPS:
  • Run this audit weekly
  • Schedule monthly compliance review
  • Implement automated remediation
"""
        return summary

def run_audit_demo():
    """Run complete audit demonstration"""
    print("\n" + "="*60)
    print("📊 SECURITY AUDIT & COMPLIANCE REPORTING")
    print("="*60)
    
    reporter = ComplianceReporter()
    
    # Generate different compliance reports
    print("\n📌 SOC2 Type II Report:")
    print("-" * 40)
    soc2 = reporter.generate_soc2_report()
    print(json.dumps(soc2, indent=2))
    
    print("\n📌 ISO27001:2022 Report:")
    print("-" * 40)
    iso27k = reporter.generate_iso27001_report()
    print(json.dumps(iso27k, indent=2))
    
    print("\n📌 GDPR Report:")
    print("-" * 40)
    gdpr = reporter.generate_gdpr_report()
    print(json.dumps(gdpr, indent=2))
    
    # Export to CSV
    csv_file = reporter.export_to_csv()
    print(f"\n✅ Audit logs exported to: {csv_file}")
    
    # Print summary
    print(reporter.generate_summary())
    
    return True

if __name__ == "__main__":
    run_audit_demo()