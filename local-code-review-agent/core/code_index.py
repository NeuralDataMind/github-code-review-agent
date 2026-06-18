import json
import sqlite3
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import SQLITE_DB_PATH, ensure_data_dirs
from core.chunker import CodeChunk
from parsers.base_parser import ParsedFile


class CodeIndex:
    def __init__(self, db_path: str | Path = SQLITE_DB_PATH):
        ensure_data_dirs()

        self.db_path = Path(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

        self.create_tables()

    def create_tables(self) -> None:
        cursor = self.conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS files (
            file_path TEXT PRIMARY KEY,
            file_name TEXT NOT NULL,
            language TEXT NOT NULL,
            content TEXT NOT NULL,
            outline_json TEXT,
            line_count INTEGER
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            chunk_id TEXT PRIMARY KEY,
            file_path TEXT NOT NULL,
            language TEXT NOT NULL,
            symbol_key TEXT,
            chunk_type TEXT NOT NULL,
            symbol_name TEXT,
            qualified_name TEXT,
            start_line INTEGER,
            end_line INTEGER,
            text TEXT NOT NULL,
            metadata_json TEXT,
            FOREIGN KEY(file_path) REFERENCES files(file_path)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS symbols (
            symbol_key TEXT PRIMARY KEY,
            file_path TEXT NOT NULL,
            language TEXT NOT NULL,
            name TEXT NOT NULL,
            qualified_name TEXT NOT NULL,
            kind TEXT NOT NULL,
            start_line INTEGER,
            end_line INTEGER,
            chunk_id TEXT,
            FOREIGN KEY(file_path) REFERENCES files(file_path),
            FOREIGN KEY(chunk_id) REFERENCES chunks(chunk_id)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS imports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT NOT NULL,
            language TEXT NOT NULL,
            module TEXT,
            imported_name TEXT,
            alias TEXT,
            import_type TEXT,
            line INTEGER,
            FOREIGN KEY(file_path) REFERENCES files(file_path)
        )
        """)

        self.conn.commit()

    def reset(self) -> None:
        cursor = self.conn.cursor()

        cursor.execute("DELETE FROM imports")
        cursor.execute("DELETE FROM symbols")
        cursor.execute("DELETE FROM chunks")
        cursor.execute("DELETE FROM files")

        self.conn.commit()

    def add_file(
        self,
        parsed_file: ParsedFile,
        content: str,
    ) -> None:
        cursor = self.conn.cursor()

        outline_json = json.dumps(
            {
                "file_path": parsed_file.file_path,
                "file_name": parsed_file.file_name,
                "language": parsed_file.language,
                "docstring": parsed_file.docstring,
                "imports": [asdict(item) for item in parsed_file.imports],
                "symbols": [asdict(item) for item in parsed_file.symbols],
                "error": parsed_file.error,
            },
            ensure_ascii=False,
        )

        cursor.execute("""
        INSERT OR REPLACE INTO files (
            file_path,
            file_name,
            language,
            content,
            outline_json,
            line_count
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            parsed_file.file_path,
            parsed_file.file_name,
            parsed_file.language,
            content,
            outline_json,
            len(content.splitlines()),
        ))

        self.conn.commit()

    def add_imports(self, parsed_file: ParsedFile) -> None:
        cursor = self.conn.cursor()

        for item in parsed_file.imports:
            cursor.execute("""
            INSERT INTO imports (
                file_path,
                language,
                module,
                imported_name,
                alias,
                import_type,
                line
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                parsed_file.file_path,
                parsed_file.language,
                item.module,
                item.name,
                item.alias,
                item.import_type,
                item.line,
            ))

        self.conn.commit()

    def add_chunks(self, chunks: List[CodeChunk]) -> None:
        cursor = self.conn.cursor()

        for chunk in chunks:
            cursor.execute("""
            INSERT OR REPLACE INTO chunks (
                chunk_id,
                file_path,
                language,
                symbol_key,
                chunk_type,
                symbol_name,
                qualified_name,
                start_line,
                end_line,
                text,
                metadata_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                chunk.chunk_id,
                chunk.file_path,
                chunk.language,
                chunk.symbol_key,
                chunk.chunk_type,
                chunk.symbol_name,
                chunk.qualified_name,
                chunk.start_line,
                chunk.end_line,
                chunk.text,
                json.dumps(chunk.metadata, ensure_ascii=False),
            ))

            if chunk.symbol_key:
                cursor.execute("""
                INSERT OR REPLACE INTO symbols (
                    symbol_key,
                    file_path,
                    language,
                    name,
                    qualified_name,
                    kind,
                    start_line,
                    end_line,
                    chunk_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    chunk.symbol_key,
                    chunk.file_path,
                    chunk.language,
                    chunk.symbol_name or "",
                    chunk.qualified_name or "",
                    chunk.chunk_type,
                    chunk.start_line,
                    chunk.end_line,
                    chunk.chunk_id,
                ))

        self.conn.commit()

    def get_file_outline(self, file_path: str) -> Optional[Dict[str, Any]]:
        cursor = self.conn.cursor()

        row = cursor.execute("""
        SELECT outline_json FROM files
        WHERE file_path = ?
        """, (file_path,)).fetchone()

        if not row:
            return None

        return json.loads(row["outline_json"])

    def get_file_content(self, file_path: str) -> Optional[Dict[str, Any]]:
        cursor = self.conn.cursor()

        row = cursor.execute("""
        SELECT file_path, language, content, line_count
        FROM files
        WHERE file_path = ?
        """, (file_path,)).fetchone()

        if not row:
            return None

        return dict(row)

    def get_chunks_by_file(self, file_path: str) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()

        rows = cursor.execute("""
        SELECT * FROM chunks
        WHERE file_path = ?
        ORDER BY start_line ASC
        """, (file_path,)).fetchall()

        return [dict(row) for row in rows]

    def get_symbol(self, symbol_key: str) -> Optional[Dict[str, Any]]:
        cursor = self.conn.cursor()

        row = cursor.execute("""
        SELECT * FROM chunks
        WHERE symbol_key = ?
        """, (symbol_key,)).fetchone()

        if not row:
            return None

        return dict(row)

    def list_symbols_for_file(self, file_path: str) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()

        rows = cursor.execute("""
        SELECT symbol_key, file_path, language, name, qualified_name, kind, start_line, end_line
        FROM symbols
        WHERE file_path = ?
        ORDER BY start_line ASC
        """, (file_path,)).fetchall()

        return [dict(row) for row in rows]

    def search_chunks_by_text(
        self,
        query: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()

        rows = cursor.execute("""
        SELECT * FROM chunks
        WHERE text LIKE ?
        LIMIT ?
        """, (f"%{query}%", limit)).fetchall()

        return [dict(row) for row in rows]

    def search_chunks_by_file_path_text(
        self,
        query: str,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        cursor = self.conn.cursor()

        rows = cursor.execute("""
        SELECT * FROM chunks
        WHERE file_path LIKE ?
        LIMIT ?
        """, (f"%{query}%", limit)).fetchall()

        return [dict(row) for row in rows]

    def close(self) -> None:
        self.conn.close()