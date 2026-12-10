"""
run.py - Root Launcher for MQIST
Runs the Flask application from the root project folder.
"""

import sys
import os

# Add mqist directory to python path
current_dir = os.path.dirname(os.path.abspath(__file__))
mqist_dir = os.path.join(current_dir, 'mqist')
if mqist_dir not in sys.path:
    sys.path.insert(0, mqist_dir)

# Ensure sys.argv[0] is absolute so Werkzeug debug reloader can restart properly
sys.argv[0] = os.path.abspath(__file__)

from app import app

if __name__ == '__main__':
    print("=" * 70)
    print("  MQIST: Manufacturing Quality Inspection and Machine Status Tracking")
    print("  Independent Academic Project inspired by Heavy Equipment Training")
    print("  Local URL: http://127.0.0.1:5000")
    print("=" * 70)
    app.run(host='127.0.0.1', port=5000, debug=True)
