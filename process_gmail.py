"""
Backward-compatible launcher — prefer: python main.py --gmail [--send] [--mark-read]

This script forwards to main.py with --gmail added automatically.
"""

from __future__ import annotations

import sys

if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--gmail" not in argv:
        argv = ["--gmail"] + argv
    sys.argv = [sys.argv[0]] + argv
    from main import main

    main()
