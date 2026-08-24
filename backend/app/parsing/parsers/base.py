from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from app.database.models import Language, SymbolType, DependencyType

@dataclass
class ParsedSymbol:
    name: str
    qualified_name: str
    symbol_type: SymbolType
    start_line: int
    end_line: int
    source_code: str
    signature: Optional[str] = None
    docstring: Optional[str] = None
    parent_name: Optional[str] = None
    decorator_list: list[str] = field(default_factory=list)
    children: list['ParsedSymbol'] = field(default_factory=list)

@dataclass
class ParsedDependency:
    source_qualified_name: str
    target_name: str
    dependency_type: DependencyType

@dataclass
class ParseResult:
    file_path: str
    language: Language
    symbols: list[ParsedSymbol]
    dependencies: list[ParsedDependency]
    parse_errors: list[str]

class BaseParser(ABC):
    @abstractmethod
    def parse(self, source_code: str, file_path: str) -> ParseResult:
        pass
