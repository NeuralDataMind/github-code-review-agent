from pathlib import Path
from parsers.base_parser import ParsedFile


class GenericParser:
    language = "generic"

    def __init__(self, language: str = "generic"):
        self.language = language

    def parse(self, file_path: Path, content: str) -> ParsedFile:
        """
        Fallback parser.

        It does not extract functions/classes.
        It only returns file-level metadata.
        The chunker will later create safe line-window chunks.
        """
        return ParsedFile(
            file_path=str(file_path),
            file_name=file_path.name,
            language=self.language,
            docstring=None,
            imports=[],
            symbols=[],
            error=None,
        )