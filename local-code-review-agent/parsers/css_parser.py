import re
from pathlib import Path

from parsers.base_parser import ParsedFile, ImportInfo, SymbolInfo


class CssParser:
    language = "css"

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

        parsed.imports = self._find_imports(content)
        parsed.symbols = self._find_rules(content)

        return parsed

    def _find_imports(self, content: str):
        imports = []

        pattern = re.compile(
            r'@import\s+(?:url\()?["\']?([^"\')]+)["\']?\)?',
            re.IGNORECASE,
        )

        for match in pattern.finditer(content):
            line_no = self._line_number(content, match.start())
            module = match.group(1).strip()

            imports.append(
                ImportInfo(
                    module=module,
                    name=None,
                    alias=None,
                    import_type="css_import",
                    line=line_no,
                )
            )

        return imports

    def _find_rules(self, content: str):
        """
        Finds simple CSS selector blocks.

        This avoids the earlier bug where @import and the next selector
        got captured together.
        """
        symbols = []
        lines = content.splitlines()

        for index, line in enumerate(lines, start=1):
            stripped = line.strip()

            if not stripped:
                continue

            if stripped.startswith("@import"):
                continue

            if "{" not in stripped:
                continue

            selector = stripped.split("{", 1)[0].strip()

            if not selector:
                continue

            # Skip at-rules for now: @media, @keyframes, etc.
            if selector.startswith("@"):
                continue

            end_line = self._find_block_end_from_line(
                lines=lines,
                start_line=index,
            )

            symbols.append(
                SymbolInfo(
                    name=selector,
                    qualified_name=selector,
                    kind="css_rule",
                    start_line=index,
                    end_line=end_line,
                    docstring=None,
                    decorators=[],
                )
            )

        return symbols

    def _find_block_end_from_line(self, lines: list[str], start_line: int) -> int:
        brace_count = 0
        started = False

        for index in range(start_line, len(lines) + 1):
            line = lines[index - 1]

            open_count = line.count("{")
            close_count = line.count("}")

            if open_count > 0:
                started = True

            brace_count += open_count
            brace_count -= close_count

            if started and brace_count <= 0:
                return index

        return start_line

    def _line_number(self, content: str, char_index: int) -> int:
        return content[:char_index].count("\n") + 1