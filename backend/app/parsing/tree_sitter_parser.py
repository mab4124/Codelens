from pathlib import Path
from typing import Optional

from app.database.models import Language
from app.parsing.parsers.base import BaseParser, ParseResult
from app.parsing.parsers.python_parser import PythonParser
from app.parsing.parsers.javascript_parser import JavaScriptParser
from app.parsing.parsers.typescript_parser import TypeScriptParser
from app.ingestion.file_filter import FilteredFile
from app.core.logging import get_logger

logger = get_logger(__name__)

class TreeSitterParser:
    def __init__(self):
        self.parsers: dict[Language, BaseParser] = {
            Language.PYTHON: PythonParser(),
            Language.JAVASCRIPT: JavaScriptParser(),
            Language.TYPESCRIPT: TypeScriptParser(),
        }

    def get_parser(self, language: Language, is_tsx: bool = False) -> BaseParser:
        if language == Language.TYPESCRIPT and is_tsx:
            return TypeScriptParser(is_tsx=True)
        if language in self.parsers:
            return self.parsers[language]
        raise ValueError(f"No parser available for language: {language}")

    def parse_file(self, file_path: Path, language: Language) -> ParseResult:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
                
            is_tsx = file_path.suffix.lower() == '.tsx'
            parser = self.get_parser(language, is_tsx)
            return parser.parse(source_code, str(file_path))
        except Exception as e:
            logger.error(f"Error parsing file {file_path}: {e}")
            return ParseResult(
                file_path=str(file_path),
                language=language,
                symbols=[],
                dependencies=[],
                parse_errors=[str(e)]
            )

    def parse_files(self, files: list[FilteredFile]) -> list[ParseResult]:
        results = []
        for file in files:
            result = self.parse_file(file.path, file.language)
            results.append(result)
        return results
