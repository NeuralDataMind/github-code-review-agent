import re
from pathlib import Path

from parsers.base_parser import ParsedFile, SymbolInfo


class HtmlParser:
    language = "html"

    def parse(self, file_path: Path, content: str) -> ParsedFile:
        parsed = ParsedFile(
            file_path=str(file_path),
            file_name=file_path.name,
            language=self.language,
            docstring=None,
            imports=[],
            symbols=[],
            error=None,
        )

        parsed.symbols.extend(self._find_forms(content))
        parsed.symbols.extend(self._find_scripts(content))
        parsed.symbols.extend(self._find_inline_handlers(content))

        return parsed

    def _find_forms(self, content: str):
        symbols = []

        pattern = re.compile(r"<form\b[^>]*>", re.IGNORECASE)

        for index, match in enumerate(pattern.finditer(content), start=1):
            start_line = self._line_number(content, match.start())
            tag = match.group(0)

            action = self._extract_attr(tag, "action") or "no-action"
            method = self._extract_attr(tag, "method") or "GET"

            name = f"form:{method.upper()}:{action}"

            symbols.append(
                SymbolInfo(
                    name=name,
                    qualified_name=name,
                    kind="html_form",
                    start_line=start_line,
                    end_line=start_line,
                    docstring=None,
                    decorators=[],
                )
            )

        return symbols

    def _find_scripts(self, content: str):
        symbols = []

        pattern = re.compile(r"<script\b[^>]*>", re.IGNORECASE)

        for index, match in enumerate(pattern.finditer(content), start=1):
            start_line = self._line_number(content, match.start())
            tag = match.group(0)

            src = self._extract_attr(tag, "src")

            if src:
                name = f"script:{src}"
            else:
                name = f"inline_script:{index}"

            symbols.append(
                SymbolInfo(
                    name=name,
                    qualified_name=name,
                    kind="html_script",
                    start_line=start_line,
                    end_line=start_line,
                    docstring=None,
                    decorators=[],
                )
            )

        return symbols

    def _find_inline_handlers(self, content: str):
        symbols = []

        pattern = re.compile(
            r"\s(onclick|onload|onerror|onmouseover|onsubmit)\s*=",
            re.IGNORECASE,
        )

        for index, match in enumerate(pattern.finditer(content), start=1):
            start_line = self._line_number(content, match.start())
            handler = match.group(1).lower()

            name = f"inline_handler:{handler}:{index}"

            symbols.append(
                SymbolInfo(
                    name=name,
                    qualified_name=name,
                    kind="html_inline_handler",
                    start_line=start_line,
                    end_line=start_line,
                    docstring=None,
                    decorators=[],
                )
            )

        return symbols

    def _extract_attr(self, tag: str, attr: str):
        pattern = re.compile(
            rf'{attr}\s*=\s*["\']([^"\']+)["\']',
            re.IGNORECASE,
        )

        match = pattern.search(tag)

        if not match:
            return None

        return match.group(1)

    def _line_number(self, content: str, char_index: int) -> int:
        return content[:char_index].count("\n") + 1