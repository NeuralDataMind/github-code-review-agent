import json
from pathlib import Path

from parsers.base_parser import ParsedFile, SymbolInfo


class JsonParser:
    language = "json"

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

        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            parsed.error = f"JSON parse error: {e}"
            return parsed

        # For JSON, we treat important top-level keys as symbols.
        # This helps configs like package.json, tsconfig.json, etc.
        if isinstance(data, dict):
            for key in data.keys():
                line_no = self._find_key_line(content, key)

                parsed.symbols.append(
                    SymbolInfo(
                        name=key,
                        qualified_name=key,
                        kind="config_key",
                        start_line=line_no,
                        end_line=line_no,
                        docstring=None,
                        decorators=[],
                    )
                )

        return parsed

    def _find_key_line(self, content: str, key: str) -> int:
        search_text = f'"{key}"'

        for index, line in enumerate(content.splitlines(), start=1):
            if search_text in line:
                return index

        return 1