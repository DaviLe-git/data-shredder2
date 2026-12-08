#!/usr/bin/env python3
"""Data Shredder — local-first personal data removal toolkit (TUI).

Run with:  python run.py   (or: python -m shredder)
"""
from shredder.app import ShredderApp

if __name__ == "__main__":
    ShredderApp().run()
