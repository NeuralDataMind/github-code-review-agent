from pathlib import Path
from typing import List

from config import IGNORED_DIRS, IGNORED_FILES
from core.language_detector import is_supported_language


def should_ignore_path(path: Path) -> bool:
    """
    Returns True if path contains ignored folders or ignored files.
    """
    if path.name in IGNORED_FILES:
        return True

    return any(part in IGNORED_DIRS for part in path.parts)


def scan_project_files(project_path: str | Path) -> List[Path]:
    """
    Scans a project folder and returns supported source files.
    """
    root = Path(project_path).resolve()

    if not root.exists():
        raise FileNotFoundError(f"Project path does not exist: {root}")

    if not root.is_dir():
        raise NotADirectoryError(f"Project path is not a directory: {root}")

    source_files: List[Path] = []

    for file_path in root.rglob("*"):
        if should_ignore_path(file_path):
            continue

        if not file_path.is_file():
            continue

        if not is_supported_language(file_path):
            continue

        source_files.append(file_path)

    return source_files


def read_file(file_path: str | Path) -> str:
    """
    Reads source file safely.
    """
    path = Path(file_path)

    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1")