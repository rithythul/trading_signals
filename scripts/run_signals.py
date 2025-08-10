#!/usr/bin/env python3
"""
Cron-friendly script for running trading signals.

This script is designed to be called from cron jobs and provides
robust error handling and logging for automated execution.
"""

import sys
import os
from pathlib import Path

# Add the parent directory to the path so we can import trading_signals
sys.path.insert(0, str(Path(__file__).parent.parent))

from trading_signals.main import main

if __name__ == "__main__":
    # Set environment variables for cron if needed
    if 'HOME' not in os.environ:
        os.environ['HOME'] = '/home/user0'
    
    # Run the main application
    sys.exit(main())