#!/usr/bin/env python3
"""
Local runner for RSS Daily Digest
Use this to test the system locally before deploying to GitHub Actions
"""
import os
import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from digest.__main__ import main

if __name__ == '__main__':
    # Set up environment variables for local testing
    # You'll need to set these to your actual Gmail credentials
    if not os.getenv('SMTP_USERNAME'):
        print("Please set SMTP_USERNAME environment variable (your Gmail address)")
        print("Example: export SMTP_USERNAME='your.email@gmail.com'")
        sys.exit(1)
    
    if not os.getenv('SMTP_PASSWORD'):
        print("Please set SMTP_PASSWORD environment variable (your Gmail App Password)")
        print("Example: export SMTP_PASSWORD='your-16-char-app-password'")
        sys.exit(1)
    
    # Example usage - modify these values for your testing
    sys.argv = [
        'run_local.py',
        '--recipient', 'your.email@gmail.com',
        '--feeds-input', '''https://feeds.feedburner.com/oreilly/radar
https://blog.codinghorror.com/rss/
https://realpython.com/feed/''',
        '--max-items', '10',
        '--dry-run'  # Remove this to actually send emails
    ]
    
    print("Running RSS Daily Digest locally...")
    print("=" * 50)
    main()
