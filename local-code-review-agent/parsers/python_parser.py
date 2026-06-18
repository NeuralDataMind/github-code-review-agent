import ast
from pathlib import Path
from typing import List

from parsers.base_parser import ParsedFile, ImportInfo, SymbolInfo


class PythonParser:
    language = "python"

    def parse(self, file_path: Path, content: str) -> ParsedFile:
        try:
            tree = ast.parse(content)
        except SyntaxError as e:
            return ParsedFile(
                file_path=str(file_path),
                file_name=file_path.name,
                language=self.language,
                docstring=None,
                imports=[],
                symbols=[],
                error=f"Syntax error during parsing: {e}",
            )

        parsed = ParsedFile(
            file_path=str(file_path),
            file_name=file_path.name,
            language=self.language,
            docstring=ast.get_docstring(tree),
            imports=[],
            symbols=[],
            error=None,
        )

        for node in tree.body:
            if isinstance(node, ast.Import):
                parsed.imports.extend(self._parse_import(node))

            elif isinstance(node, ast.ImportFrom):
                parsed.imports.extend(self._parse_import_from(node))

            elif isinstance(node, ast.ClassDef):
                parsed.symbols.append(self._parse_class(node))

                for child in node.body:
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        parsed.symbols.append(
                            self._parse_method(
                                class_name=node.name,
                                node=child,
                            )
                        )

            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                parsed.symbols.append(self._parse_function(node))

        return parsed

    def _parse_import(self, node: ast.Import) -> List[ImportInfo]:
        imports = []

        for alias in node.names:
            imports.append(
                ImportInfo(
                    module=alias.name,
                    name=None,
                    alias=alias.asname,
                    import_type="import",
                    line=node.lineno,
                )
            )

        return imports

    def _parse_import_from(self, node: ast.ImportFrom) -> List[ImportInfo]:
        imports = []
        module = node.module or ""

        for alias in node.names:
            imports.append(
                ImportInfo(
                    module=module,
                    name=alias.name,
                    alias=alias.asname,
                    import_type="from_import",
                    line=node.lineno,
                )
            )

        return imports

    def _parse_class(self, node: ast.ClassDef) -> SymbolInfo:
        return SymbolInfo(
            name=node.name,
            qualified_name=node.name,
            kind="class",
            start_line=node.lineno,
            end_line=getattr(node, "end_lineno", node.lineno),
            docstring=ast.get_docstring(node),
            decorators=self._get_decorators(node),
        )

    def _parse_method(
        self,
        class_name: str,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
    ) -> SymbolInfo:
        return SymbolInfo(
            name=node.name,
            qualified_name=f"{class_name}.{node.name}",
            kind="async_method" if isinstance(node, ast.AsyncFunctionDef) else "method",
            start_line=node.lineno,
            end_line=getattr(node, "end_lineno", node.lineno),
            docstring=ast.get_docstring(node),
            decorators=self._get_decorators(node),
        )

    def _parse_function(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
    ) -> SymbolInfo:
        return SymbolInfo(
            name=node.name,
            qualified_name=node.name,
            kind="async_function" if isinstance(node, ast.AsyncFunctionDef) else "function",
            start_line=node.lineno,
            end_line=getattr(node, "end_lineno", node.lineno),
            docstring=ast.get_docstring(node),
            decorators=self._get_decorators(node),
        )

    def _get_decorators(self, node: ast.AST) -> List[str]:
        decorators = []

        for decorator in getattr(node, "decorator_list", []):
            try:
                decorators.append(ast.unparse(decorator))
            except Exception:
                decorators.append("<unknown_decorator>")

        return decorators