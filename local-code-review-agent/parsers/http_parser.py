import re
from pathlib import Path

from parsers.base_parser import ParsedFile, SymbolInfo


class HttpParser:
    language = "http"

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

        lines = content.splitlines()

        request_pattern = re.compile(
            r"^\s*(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(.+)",
            re.IGNORECASE,
        )

        for index, line in enumerate(lines, start=1):
            match = request_pattern.match(line)

            if not match:
                continue

            method = match.group(1).upper()
            url = match.group(2).strip()

            name = f"{method} {url}"
            qualified_name = name

            end_line = self._find_request_end(lines, index)

            parsed.symbols.append(
                SymbolInfo(
                    name=name,
                    qualified_name=qualified_name,
                    kind="http_request",
                    start_line=index,
                    end_line=end_line,
                    docstring=None,
                    decorators=[],
                )
            )

        return parsed

    def _find_request_end(self, lines: list[str], start_line: int) -> int:
        """
        Ends request at next ### separator or next request start.
        """
        request_pattern = re.compile(
            r"^\s*(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+",
            re.IGNORECASE,
        )

        for index in range(start_line + 1, len(lines) + 1):
            line = lines[index - 1].strip()

            if line.startswith("###"):
                return index - 1

            if request_pattern.match(line):
                return index - 1

        return len(lines)