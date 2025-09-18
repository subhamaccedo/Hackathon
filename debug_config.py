#!/usr/bin/env python3
"""
Debug email configuration loading.
"""

import os
import sys
from dotenv import load_dotenv

# Add the project root to the Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

def debug_config():
    """Debug configuration loading."""
    print("🔍 Debugging Configuration Loading...")
    
    # Check the .env file path
    env_path = os.path.join(project_root, 'config', '.env')
    print(f"📄 .env file path: {env_path}")
    print(f"📄 .env file exists: {os.path.exists(env_path)}")
    
    if os.path.exists(env_path):
        print(f"📄 .env file size: {os.path.getsize(env_path)} bytes")
        
        # Read and print relevant lines
        with open(env_path, 'r') as f:
            lines = f.readlines()
            for i, line in enumerate(lines, 1):
                if 'EMAIL' in line.upper() and not line.strip().startswith('#'):
                    print(f"  Line {i}: {line.strip()}")
    
    # Load environment variables
    load_result = load_dotenv(env_path)
    print(f"📄 load_dotenv result: {load_result}")
    
    # Check environment variables
    email_vars = ['EMAIL_FROM', 'EMAIL_TO', 'EMAIL_SMTP_SERVER', 'EMAIL_PASSWORD', 'ENABLE_EMAIL_NOTIFICATIONS']
    print(f"\n📧 Environment Variables:")
    for var in email_vars:
        value = os.getenv(var, 'NOT_SET')
        # Mask password
        if 'PASSWORD' in var and value != 'NOT_SET':
            display_value = f"{'*' * len(value)}"
        else:
            display_value = value
        print(f"  {var}: {display_value}")
    
    # Test config loading
    print(f"\n⚙️ Testing Config Class:")
    try:
        from src.utils.config import Config
        config = Config()
        print(f"  EMAIL_FROM: '{config.EMAIL_FROM}'")
        print(f"  EMAIL_TO: '{config.EMAIL_TO}'")
        print(f"  EMAIL_SMTP_SERVER: '{config.EMAIL_SMTP_SERVER}'")
        print(f"  ENABLE_EMAIL_NOTIFICATIONS: {config.ENABLE_EMAIL_NOTIFICATIONS}")
    except Exception as e:
        print(f"  ERROR: {e}")

if __name__ == "__main__":
    debug_config()
