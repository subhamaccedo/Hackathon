#!/usr/bin/env python3
"""
Repository Security Checker
Scans for potential sensitive information before publishing.
"""
import os
import re
import sys
from pathlib import Path

class SecurityChecker:
    """Check repository for sensitive information."""
    
    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path)
        self.sensitive_patterns = [
            # API tokens (common patterns)
            r'ya29\.[a-zA-Z0-9_-]+',  # Google OAuth tokens
            r'Bearer\s+[a-zA-Z0-9_-]+',  # Bearer tokens
            r'ghp_[a-zA-Z0-9]{36}',  # GitHub tokens
            r'sk-[a-zA-Z0-9]{48}',  # OpenAI tokens
            
            # Email addresses (real ones)
            r'[a-zA-Z0-9._%+-]+@(?!example\.com|test\.com|demo\.com)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
            
            # SMTP passwords (non-placeholder)
            r'EMAIL_PASSWORD=(?!your_|demo_|example_|test_)[a-zA-Z0-9]+',
            
            # UUIDs (potential IDs)
            r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
            
            # Long random strings (potential keys)
            r'[A-Za-z0-9]{32,}(?![x]{4,})',  # Exclude placeholder x's
        ]
        
        self.safe_placeholders = [
            'your_nest_access_token_here',
            'YOUR_ENTERPRISE_ID',
            'YOUR_PROJECT_ID', 
            'YOUR_DEVICE_ID',
            'your_email@example.com',
            'recipient@example.com',
            'demo@example.com',
            'your_email_password',
            'demo_password',
            'example_password',
            'xxxxxxxx'
        ]
    
    def is_ignored_file(self, file_path: Path) -> bool:
        """Check if file should be ignored."""
        ignored_patterns = [
            'PRIVATE_CREDENTIALS.txt',
            '.git/',
            '__pycache__/',
            '.env',
            'venv/',
            '.venv/',
            'node_modules/',
            '*.pyc',
            '*.log'
        ]
        
        file_str = str(file_path)
        return any(pattern in file_str for pattern in ignored_patterns)
    
    def scan_file(self, file_path: Path) -> list:
        """Scan a single file for sensitive information."""
        issues = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                
            for line_num, line in enumerate(content.split('\n'), 1):
                for pattern in self.sensitive_patterns:
                    matches = re.findall(pattern, line)
                    
                    for match in matches:
                        # Skip if it's a safe placeholder
                        if any(placeholder in match for placeholder in self.safe_placeholders):
                            continue
                            
                        # Skip if it's clearly a placeholder (all x's, etc.)
                        if re.match(r'^[x]+$', match) or match.lower() in ['xxx', 'xxxx']:
                            continue
                            
                        issues.append({
                            'file': file_path,
                            'line': line_num,
                            'match': match,
                            'context': line.strip()
                        })
                        
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            
        return issues
    
    def scan_repository(self) -> dict:
        """Scan the entire repository."""
        print(f"🔍 Scanning repository: {self.repo_path}")
        print("=" * 50)
        
        all_issues = []
        files_scanned = 0
        
        for file_path in self.repo_path.rglob('*'):
            if file_path.is_file() and not self.is_ignored_file(file_path):
                # Only scan text files
                if file_path.suffix in ['.py', '.md', '.txt', '.env', '.json', '.yaml', '.yml', '.sh']:
                    files_scanned += 1
                    issues = self.scan_file(file_path)
                    all_issues.extend(issues)
        
        return {
            'files_scanned': files_scanned,
            'issues': all_issues
        }
    
    def generate_report(self) -> bool:
        """Generate security report."""
        results = self.scan_repository()
        
        print(f"Files scanned: {results['files_scanned']}")
        print(f"Issues found: {len(results['issues'])}")
        print()
        
        if not results['issues']:
            print("✅ REPOSITORY IS CLEAN")
            print("No sensitive information detected!")
            print()
            print("🚀 Safe to publish to public repository")
            return True
        
        print("❌ SENSITIVE INFORMATION DETECTED")
        print("The following issues were found:")
        print()
        
        for issue in results['issues']:
            print(f"📁 File: {issue['file']}")
            print(f"📍 Line {issue['line']}: {issue['match']}")
            print(f"💬 Context: {issue['context']}")
            print("-" * 40)
        
        print()
        print("🚨 DO NOT PUBLISH until these issues are resolved!")
        print()
        print("Recommended actions:")
        print("1. Replace sensitive values with placeholders")
        print("2. Move real credentials to PRIVATE_CREDENTIALS.txt")
        print("3. Ensure .gitignore excludes sensitive files")
        print("4. Re-run this security check")
        
        return False

def main():
    """Main function."""
    print("🔒 Repository Security Checker")
    print("=" * 50)
    
    repo_path = sys.argv[1] if len(sys.argv) > 1 else "."
    
    checker = SecurityChecker(repo_path)
    is_safe = checker.generate_report()
    
    sys.exit(0 if is_safe else 1)

if __name__ == "__main__":
    main()
