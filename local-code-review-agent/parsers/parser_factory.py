from typing import Optional

from parsers.base_parser import BaseParser
from parsers.python_parser import PythonParser
from parsers.javascript_parser import JavaScriptParser
from parsers.typescript_parser import TypeScriptParser
from parsers.json_parser import JsonParser
from parsers.yaml_parser import YamlParser
from parsers.http_parser import HttpParser
from parsers.html_parser import HtmlParser
from parsers.css_parser import CssParser
from parsers.generic_parser import GenericParser


def get_parser(language: Optional[str]) -> Optional[BaseParser]:
    """
    Returns the correct parser for a detected language.

    Phase 2A:
    - python gets real AST parser
    - other supported languages use GenericParser for now
    - unsupported files return None
    """

    if language is None:
        return None

    if language == "python":
        return PythonParser()
    
    if language == "javascript":
        return JavaScriptParser()
    
    if language == "typescript":
        return TypeScriptParser()
    
    if language == "json":
        return JsonParser()
    
    if language == "yaml":
        return YamlParser()
    
    if language == "http":
        return HttpParser()
    
    if language == "html":
        return HtmlParser()
    
    if language in {"css", "scss"}:
        return CssParser()
    
    return GenericParser(language=language)