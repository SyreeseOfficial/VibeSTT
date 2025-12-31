import os
import time
import subprocess
from pathlib import Path

# Paths
BASE_DIR = Path("/home/sy/Documents/Code/VibeSTT")
SCRIPT = BASE_DIR / "vibestt.py"
PID_FILE = Path("/tmp/vibestt.pid")

def test_pid_cleanup():
    print("Testing PID cleanup...")
    # 1. Create stale PID file
    with open(PID_FILE, 'w') as f:
        f.write("999999") # Non-existent PID
    
    # 2. Run script (should detect stale PID, fail to kill, and delete it)
    # running without args triggers main() -> else logic
    # But wait, without args it spawns ghostty.
    # We don't want to spawn ghostty in this test if we can help it, 
    # but the logic is coupled.
    # However, if it hits the "PID exists" branch, it does NOT spawn ghostty.
    # It attempts to kill, catches error, deletes file.
    # So if we provide a PID file, it should NOT spawn ghostty.
    
    subprocess.run(["python3", str(SCRIPT)])
    
    if not PID_FILE.exists():
        print("SUCCESS: Stale PID file removed.")
    else:
        print("FAILURE: PID file still exists.")

if __name__ == "__main__":
    test_pid_cleanup()
