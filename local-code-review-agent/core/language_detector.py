from pathlib import Path
from typing import Optional


EXTENSION_TO_LANGUAGE = {
    ".py": "python",

    ".js": "javascript",
    ".jsx": "javascript",

    ".ts": "typescript",
    ".tsx": "typescript",

    ".html": "html",
    ".htm": "html",

    ".css": "css",
    ".scss": "scss",

    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",

    ".http": "http",
    ".rest": "http",

    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".c": "c",
    ".cpp": "cpp",
    ".h": "c",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".php": "php",
    ".rb": "ruby",
}

def detect_language(file_path: str | Path) -> Optional[str]:
    """
    Detects programming language from file extension.

    Returns:
        language name as string, or None if unsupported.
    """
    path = Path(file_path)
    extension = path.suffix.lower()

    return EXTENSION_TO_LANGUAGE.get(extension)


def is_supported_language(file_path: str | Path) -> bool:
    """
    Checks whether a file is supported by the agent.
    """
    return detect_language(file_path) is not None


def get_supported_extensions() -> set[str]:
    """
    Returns supported file extensions.
    """
    return set(EXTENSION_TO_LANGUAGE.keys())