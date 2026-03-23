#!/usr/bin/env python3
"""Launcher: run from repo root with v1 in sys.path"""
import sys
import os
from pathlib import Path

repo_root = Path(__file__).parent
sys.path.insert(0, str(repo_root / 'v1'))
os.chdir(str(repo_root))  # ensures .env is found

# re-run main
from src.main import run
run()
