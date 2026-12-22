import argparse
import hashlib
import json
import os
from datetime import datetime, timezone

BASELINE_FILE = "baseline.json"
LOG_FILE = "fim_alerts.log"


def calculate_sha256(filepath: str) -> str | None:
    """File ka SHA-256 hash chunk-by-chunk calculate karta hai."""
    sha256 = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            while chunk := f.read(4096):
                sha256.update(chunk)
        return sha256.hexdigest()
    except (PermissionError, FileNotFoundError, OSError):
        return None


def scan_directory(target_dir: str) -> dict[str, str]:
    """Directory ki saari files scan karke {relative_path: hash} return karta hai."""
    file_hashes = {}
    for root, _, files in os.walk(target_dir):
        for filename in files:
            full_path = os.path.join(root, filename)
            rel_path = os.path.relpath(full_path, target_dir)
            file_hash = calculate_sha256(full_path)
            if file_hash:
                file_hashes[rel_path] = file_hash
    return file_hashes


def log_alert(event_type: str, filepath: str) -> None:
    """Alerts ko console aur log file dono mein record karta hai."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    entry = f"[{timestamp}] [{event_type}] {filepath}"
    print(entry)
    with open(LOG_FILE, "a", encoding="utf-8") as log:
        log.write(entry + "\n")


def create_baseline(target_dir: str) -> None:
    """Initial clean state ka baseline JSON generate karta hai."""
    hashes = scan_directory(target_dir)
    data = {
        "target_directory": os.path.abspath(target_dir),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "files": hashes,
    }
    with open(BASELINE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    print(f"[+] Baseline created for '{target_dir}' ({len(hashes)} files indexed).")


def verify_integrity(target_dir: str) -> None:
    """Current directory state ko saved baseline se compare karta hai."""
    if not os.path.exists(BASELINE_FILE):
        print("[-] Baseline file nahi mili. Pehle '--mode init' run karo.")
        return

    with open(BASELINE_FILE, "r", encoding="utf-8") as f:
        baseline_data = json.load(f)

    old_files = baseline_data.get("files", {})
    current_files = scan_directory(target_dir)
    changes_detected = False

    # 1. Check Modified aur New files
    for path, current_hash in current_files.items():
        if path not in old_files:
            log_alert("NEW_FILE", path)
            changes_detected = True
        elif old_files[path] != current_hash:
            log_alert("MODIFIED", path)
            changes_detected = True

    # 2. Check Deleted files
    for path in old_files:
        if path not in current_files:
            log_alert("DELETED", path)
            changes_detected = True

    if not changes_detected:
        print("[OK] Koi unauthorized change detect nahi hua.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Python File Integrity Monitoring (FIM) Tool")
    parser.add_argument("--dir", required=True, help="Monitor karne wali directory ka path")
    parser.add_argument("--mode", choices=["init", "check"], required=True, help="'init' baseline banane ke liye, 'check' verify karne ke liye")
    args = parser.parse_args()

    if not os.path.isdir(args.dir):
        print(f"[-] Invalid directory: {args.dir}")
        exit(1)

    if args.mode == "init":
        create_baseline(args.dir)
    elif args.mode == "check":
        verify_integrity(args.dir)