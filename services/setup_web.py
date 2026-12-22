"""Stable entry point for the device's temporary LAN setup website."""
import sys
from setup_portal.lifecycle import call, serve

if __name__ == "__main__" and sys.argv[1:2] == ["serve"]:
    serve(sys.argv[2] if len(sys.argv) == 3 else "https")
