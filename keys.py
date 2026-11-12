"""Read a secret from the environment (cloud runs) or, failing that, the macOS keychain (local runs)."""
import os, shutil, subprocess, sys


def secret(name):
    v = os.environ.get(name, "").strip()
    if v:
        return v
    if shutil.which("security"):
        r = subprocess.run(["security", "find-generic-password", "-s", name, "-w"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    sys.exit(f"{name} is not set (environment variable or macOS keychain)")
