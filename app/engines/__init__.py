"""Pluggable processing engines (image, PDF, ...).

Engines are pure Python — they must never import PySide6 or desktop UI
modules so they stay reusable by a future web backend.
"""
