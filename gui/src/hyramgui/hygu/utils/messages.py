"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
You should have received a copy of the BSD License along with HELPR.

What the app says when a file operation fails. Plain sentences naming the thing the user can
act on -- the folder, the file -- never an errno.
"""
from pathlib import Path


def save_error_message(filepath: Path, err: OSError) -> str:
    """Says what went wrong in the user's terms, naming the thing they can fix."""
    if isinstance(err, FileNotFoundError):
        return f"Could not save {filepath.name}: the folder {filepath.parent} does not exist"
    if isinstance(err, PermissionError):
        return f"Could not save {filepath.name}: no permission to write to {filepath.parent}"
    if isinstance(err, IsADirectoryError):
        return f"Could not save {filepath.name}: that name is already a folder"
    return f"Could not save {filepath.name}: {err.strerror or err}"


def load_error_message(filepath: Path, err: Exception) -> str:
    if isinstance(err, FileNotFoundError):
        return f"Could not open {filepath.name}: the file no longer exists"
    if isinstance(err, PermissionError):
        return f"Could not open {filepath.name}: no permission to read it"
    if isinstance(err, ValueError):  # json.JSONDecodeError subclasses ValueError
        return f"Could not open {filepath.name}: it is not a valid save file"
    return f"Could not open {filepath.name}: {getattr(err, 'strerror', None) or err}"
