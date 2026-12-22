# File Integrity Monitoring System (FIM)

A lightweight Python CLI tool that detects unauthorized file modifications, additions, and deletions by generating and verifying SHA-256 cryptographic baselines.

## Usage

1. **Create a baseline snapshot:**
   ```bash
   python fim.py --dir ./target_folder --mode init