from pathlib import Path

import yaml

from parsers.base_parser import ParsedFile, SymbolInfo


class YamlParser:
    language = "yaml"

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
            data = yaml.safe_load(content)
        except yaml.YAMLError as e:
            parsed.error = f"YAML parse error: {e}"
            return parsed

        if isinstance(data, dict):
            for key in data.keys():
                line_no = self._find_key_line(content, key)

                parsed.symbols.append(
                    SymbolInfo(
                        name=str(key),
                        qualified_name=str(key),
                        kind="config_key",
                        start_line=line_no,
                        end_line=line_no,
                        docstring=None,
                        decorators=[],
                    )
                )

        return parsed

    def _find_key_line(self, content: str, key: str) -> int:
        search_text = f"{key}:"

        for index, line in enumerate(content.splitlines(), start=1):
            if line.strip().startswith(search_text):
                return index

        return 1