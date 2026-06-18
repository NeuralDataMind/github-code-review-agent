import re
from pathlib import Path
from typing import List

from parsers.base_parser import ParsedFile, ImportInfo, SymbolInfo


class JavaScriptParser:
    language = "javascript"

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

        parsed.imports = self._parse_imports(lines)
        parsed.symbols = self._parse_symbols(lines)

        return parsed

    def _parse_imports(self, lines: List[str]) -> List[ImportInfo]:
        imports: List[ImportInfo] = []

        import_patterns = [
            # import x from "module"
            re.compile(r'^\s*import\s+(.+?)\s+from\s+[\'"](.+?)[\'"]'),

            # import "module"
            re.compile(r'^\s*import\s+[\'"](.+?)[\'"]'),

            # const x = require("module")
            re.compile(r'^\s*(?:const|let|var)\s+(.+?)\s*=\s*require\([\'"](.+?)[\'"]\)'),
        ]

        for line_no, line in enumerate(lines, start=1):
            line = line.strip()

            if not line:
                continue

            # import x from "module"
            match = import_patterns[0].match(line)
            if match:
                name_part = match.group(1).strip()
                module = match.group(2).strip()

                imports.append(
                    ImportInfo(
                        module=module,
                        name=name_part,
                        alias=None,
                        import_type="import_from",
                        line=line_no,
                    )
                )
                continue

            # import "module"
            match = import_patterns[1].match(line)
            if match:
                module = match.group(1).strip()

                imports.append(
                    ImportInfo(
                        module=module,
                        name=None,
                        alias=None,
                        import_type="side_effect_import",
                        line=line_no,
                    )
                )
                continue

            # const x = require("module")
            match = import_patterns[2].match(line)
            if match:
                name_part = match.group(1).strip()
                module = match.group(2).strip()

                imports.append(
                    ImportInfo(
                        module=module,
                        name=name_part,
                        alias=None,
                        import_type="require",
                        line=line_no,
                    )
                )

        return imports

    def _parse_symbols(self, lines: List[str]) -> List[SymbolInfo]:
        symbols: List[SymbolInfo] = []

        class_ranges = self._find_class_ranges(lines)

        # Classes
        for class_name, start_line, end_line in class_ranges:
            symbols.append(
                SymbolInfo(
                    name=class_name,
                    qualified_name=class_name,
                    kind="class",
                    start_line=start_line,
                    end_line=end_line,
                    docstring=None,
                    decorators=[],
                )
            )

            methods = self._find_methods_in_class(
                lines=lines,
                class_name=class_name,
                class_start=start_line,
                class_end=end_line,
            )

            symbols.extend(methods)

        # Top-level functions / arrows
        symbols.extend(
            self._find_top_level_functions(
                lines=lines,
                class_ranges=class_ranges,
            )
        )

        symbols.sort(key=lambda item: item.start_line)

        return symbols

    def _find_class_ranges(self, lines: List[str]) -> List[tuple[str, int, int]]:
        class_ranges = []

        class_pattern = re.compile(
            r'^\s*(?:export\s+default\s+|export\s+)?class\s+([A-Za-z_$][\w$]*)'
        )

        for index, line in enumerate(lines):
            match = class_pattern.match(line)

            if not match:
                continue

            class_name = match.group(1)
            start_line = index + 1
            end_line = self._find_block_end(lines, index)

            class_ranges.append((class_name, start_line, end_line))

        return class_ranges

    def _find_methods_in_class(
        self,
        lines: List[str],
        class_name: str,
        class_start: int,
        class_end: int,
    ) -> List[SymbolInfo]:
        methods: List[SymbolInfo] = []

        method_pattern = re.compile(
            r'^\s*(?:async\s+)?([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{'
        )

        for line_no in range(class_start, class_end + 1):
            line = lines[line_no - 1]

            match = method_pattern.match(line)

            if not match:
                continue

            method_name = match.group(1)

            # skip constructor if you do not want it; for now keep it
            method_start_index = line_no - 1
            method_end = self._find_block_end(lines, method_start_index)

            methods.append(
                SymbolInfo(
                    name=method_name,
                    qualified_name=f"{class_name}.{method_name}",
                    kind="method",
                    start_line=line_no,
                    end_line=method_end,
                    docstring=None,
                    decorators=[],
                )
            )

        return methods

    def _find_top_level_functions(
        self,
        lines: List[str],
        class_ranges: List[tuple[str, int, int]],
    ) -> List[SymbolInfo]:
        symbols: List[SymbolInfo] = []

        function_patterns = [
            # function getEmail(user) {}
            re.compile(
                r'^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{'
            ),

            # const getEmail = (user) => {}
            re.compile(
                r'^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>'
            ),

            # const getEmail = function(user) {}
            re.compile(
                r'^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?function\s*\([^)]*\)\s*\{'
            ),
        ]

        for index, line in enumerate(lines):
            line_no = index + 1

            if self._is_inside_class(line_no, class_ranges):
                continue

            for pattern in function_patterns:
                match = pattern.match(line)

                if not match:
                    continue

                function_name = match.group(1)
                end_line = self._find_block_end(lines, index)

                symbols.append(
                    SymbolInfo(
                        name=function_name,
                        qualified_name=function_name,
                        kind="function",
                        start_line=line_no,
                        end_line=end_line,
                        docstring=None,
                        decorators=[],
                    )
                )

                break

        return symbols

    def _is_inside_class(
        self,
        line_no: int,
        class_ranges: List[tuple[str, int, int]],
    ) -> bool:
        for _, start_line, end_line in class_ranges:
            if start_line <= line_no <= end_line:
                return True

        return False

    def _find_block_end(self, lines: List[str], start_index: int) -> int:
        """
        Finds end line using simple brace counting.

        This is regex/simple parsing, not full JS parsing.
        """
        brace_count = 0
        started = False

        for index in range(start_index, len(lines)):
            line = self._strip_string_literals(lines[index])

            open_count = line.count("{")
            close_count = line.count("}")

            if open_count > 0:
                started = True

            brace_count += open_count
            brace_count -= close_count

            if started and brace_count <= 0:
                return index + 1

        return start_index + 1

    def _strip_string_literals(self, line: str) -> str:
        """
        Removes simple string contents to reduce brace-count mistakes.
        Not perfect, but enough for Phase 2B.
        """
        line = re.sub(r'"(?:\\.|[^"\\])*"', '""', line)
        line = re.sub(r"'(?:\\.|[^'\\])*'", "''", line)
        line = re.sub(r'`(?:\\.|[^`\\])*`', "``", line)

        return line