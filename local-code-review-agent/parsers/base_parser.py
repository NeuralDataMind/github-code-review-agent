from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Protocol, Dict, Any


@dataclass
class ImportInfo:
    module: Optional[str]
    name: Optional[str]
    alias: Optional[str]
    import_type: str
    line: Optional[int] = None


@dataclass
class SymbolInfo:
    name: str
    qualified_name: str
    kind: str
    start_line: int
    end_line: int
    docstring: Optional[str] = None
    decorators: List[str] = field(default_factory=list)


@dataclass
class ParsedFile:
    file_path: str
    file_name: str
    language: str
    docstring: Optional[str]
    imports: List[ImportInfo] = field(default_factory=list)
    symbols: List[SymbolInfo] = field(default_factory=list)
    error: Optional[str] = None


class BaseParser(Protocol):
    """
    Parser interface.

    Every language parser must return the same ParsedFile format.
    """

    language: str

    def parse(self, file_path: Path, content: str) -> ParsedFile:
        ...