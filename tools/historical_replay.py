"""Confine historical reconstruction mutations to their temporary tree."""
from pathlib import Path


def replay_destination(root, name):
    root = Path(root).resolve()
    relative = Path(name)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('unsafe historical reconstruction destination')
    destination = root / relative
    if not destination.resolve().is_relative_to(root):
        raise ValueError('historical reconstruction destination escapes temporary tree')
    return destination
