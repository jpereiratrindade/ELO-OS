#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compatibility entry point; prefer elo-ambient.py install."""
import runpy
import sys
from pathlib import Path

if __name__ == '__main__':
    entry = runpy.run_path(str(Path(__file__).with_name('elo-ambient.py')))
    entry['main'](['install', *sys.argv[1:]])
