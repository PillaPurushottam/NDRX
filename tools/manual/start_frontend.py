#!/usr/bin/env python3
"""Start the Dellivery NDR Rescue frontend dev server with --bypass-lock."""

import subprocess
import sys
import os

repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
frontend_dir = os.path.join(repo_dir, "frontend")

print("Starting Dellivery NDR Rescue frontend...")
print(f"Frontend directory: {frontend_dir}")
print("URL: http://localhost:5173")
print("Press Ctrl+C to stop")
print()

try:
    subprocess.run(
        ["npm", "run", "dev", "--", "--bypass-lock"],
        cwd=frontend_dir,
        check=True,
    )
except KeyboardInterrupt:
    print("\nFrontend server stopped.")
except FileNotFoundError:
    print("Error: npm not found. Please install Node.js first.")
    sys.exit(1)
except subprocess.CalledProcessError as e:
    print(f"Error: Frontend server exited with code {e.returncode}")
    sys.exit(1)
