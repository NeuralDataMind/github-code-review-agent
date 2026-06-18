from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import (
    MAX_FILE_CHUNK_LINES,
    MAX_SYMBOL_CHUNK_LINES,
    LEADING_COMMENT_LINES,
)
from parsers.base_parser import ParsedFile, SymbolInfo


@dataclass
class CodeChunk:
    chunk_id: str
    file_path: str
    language: str
    chunk_type: str
    start_line: int
    end_line: int
    text: str
    symbol_key: Optional[str] = None
    symbol_name: Optional[str] = None
    qualified_name: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


def extract_lines(content: str, start_line: int, end_line: int) -> str:
    lines = content.splitlines()

    if not lines:
        return ""

    start = max(start_line - 1, 0)
    end = min(end_line, len(lines))

    return "\n".join(lines[start:end])


def expand_start_for_leading_comments(
    content: str,
    start_line: int,
    max_extra_lines: int = LEADING_COMMENT_LINES,
) -> int:
    """
    Expands chunk start upward to include nearby comments/blank lines.
    Useful because AST node ranges may miss comments above a function.
    """
    lines = content.splitlines()
    current = start_line - 1
    min_line = max(0, current - max_extra_lines)

    while current - 1 >= min_line:
        previous_line = lines[current - 1].strip()

        if (
            previous_line.startswith("#")
            or previous_line.startswith("//")
            or previous_line.startswith("/*")
            or previous_line.startswith("*")
            or previous_line == ""
        ):
            current -= 1
        else:
            break

    return current + 1


def make_symbol_key(file_path: str, qualified_name: str) -> str:
    return f"{file_path}::{qualified_name}"


def create_symbol_chunk(
    parsed_file: ParsedFile,
    content: str,
    symbol: SymbolInfo,
) -> CodeChunk:
    file_path = parsed_file.file_path

    start_line = expand_start_for_leading_comments(
        content=content,
        start_line=symbol.start_line,
    )

    end_line = symbol.end_line
    line_count = end_line - start_line + 1

    if line_count > MAX_SYMBOL_CHUNK_LINES:
        # Phase 2A fallback: bounded symbol window.
        end_line = start_line + MAX_SYMBOL_CHUNK_LINES - 1
        chunk_type = f"{symbol.kind}_window"
    else:
        chunk_type = symbol.kind

    text = extract_lines(content, start_line, end_line)

    symbol_key = make_symbol_key(file_path, symbol.qualified_name)

    return CodeChunk(
        chunk_id=f"{symbol_key}:{start_line}-{end_line}",
        file_path=file_path,
        language=parsed_file.language,
        chunk_type=chunk_type,
        start_line=start_line,
        end_line=end_line,
        text=text,
        symbol_key=symbol_key,
        symbol_name=symbol.name,
        qualified_name=symbol.qualified_name,
        metadata={
            "docstring": symbol.docstring,
            "decorators": symbol.decorators,
        },
    )


def create_file_chunk(
    parsed_file: ParsedFile,
    content: str,
) -> Optional[CodeChunk]:
    lines = content.splitlines()

    if not content.strip():
        return None

    if len(lines) > MAX_FILE_CHUNK_LINES:
        return None

    file_path = parsed_file.file_path

    return CodeChunk(
        chunk_id=f"{file_path}::file",
        file_path=file_path,
        language=parsed_file.language,
        chunk_type="file",
        start_line=1,
        end_line=len(lines),
        text=content,
        symbol_key=None,
        symbol_name=None,
        qualified_name=None,
        metadata={
            "file_name": parsed_file.file_name,
            "docstring": parsed_file.docstring,
        },
    )


def create_window_chunks(
    parsed_file: ParsedFile,
    content: str,
    window_size: int = 80,
    overlap: int = 10,
) -> List[CodeChunk]:
    """
    Fallback chunks for files without parsed symbols.
    Used for generic parser / unsupported syntax extraction.
    """
    lines = content.splitlines()

    if not content.strip():
        return []

    chunks: List[CodeChunk] = []
    file_path = parsed_file.file_path

    start = 1

    while start <= len(lines):
        end = min(start + window_size - 1, len(lines))
        text = extract_lines(content, start, end)

        chunks.append(
            CodeChunk(
                chunk_id=f"{file_path}::window::{start}-{end}",
                file_path=file_path,
                language=parsed_file.language,
                chunk_type="window",
                start_line=start,
                end_line=end,
                text=text,
                metadata={
                    "file_name": parsed_file.file_name,
                },
            )
        )

        if end == len(lines):
            break

        start = end - overlap + 1

    return chunks


def create_code_chunks(
    parsed_file: ParsedFile,
    content: str,
) -> List[CodeChunk]:
    """
    Language-agnostic chunking.

    Priority:
    1. file chunk if small
    2. symbol chunks if parser found symbols
    3. fallback window chunks if no symbols
    """
    chunks: List[CodeChunk] = []

    file_chunk = create_file_chunk(parsed_file, content)

    if file_chunk:
        chunks.append(file_chunk)

    if parsed_file.symbols:
        for symbol in parsed_file.symbols:
            chunk = create_symbol_chunk(
                parsed_file=parsed_file,
                content=content,
                symbol=symbol,
            )

            if chunk.text.strip():
                chunks.append(chunk)
    else:
        # For generic languages or files with no detected symbols
        chunks.extend(
            create_window_chunks(
                parsed_file=parsed_file,
                content=content,
            )
        )

    return chunks