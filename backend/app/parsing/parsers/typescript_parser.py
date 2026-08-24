import tree_sitter_typescript as tsts
from tree_sitter import Language as TSLanguage, Parser, Node

from app.database.models import Language, SymbolType, DependencyType
from app.parsing.parsers.base import BaseParser, ParseResult, ParsedSymbol, ParsedDependency
from app.core.logging import get_logger

logger = get_logger(__name__)
TS_LANGUAGE = TSLanguage(tsts.language_typescript())
TSX_LANGUAGE = TSLanguage(tsts.language_tsx())

class TypeScriptParser(BaseParser):
    def __init__(self, is_tsx: bool = False):
        self.parser = Parser()
        self.parser.language = TSX_LANGUAGE if is_tsx else TS_LANGUAGE
        self.is_tsx = is_tsx

    def _extract_source(self, source_bytes: bytes, node: Node) -> str:
        return source_bytes[node.start_byte:node.end_byte].decode('utf-8', errors='replace')

    def parse(self, source_code: str, file_path: str) -> ParseResult:
        symbols = []
        dependencies = []
        parse_errors = []
        
        source_bytes = source_code.encode('utf-8')
        tree = self.parser.parse(source_bytes)
        
        if tree.root_node.has_error:
            parse_errors.append("Syntax error(s) found in tree.")

        def visit(node: Node, parent_name: str | None = None, parent_qname: str | None = None):
            if node.type in ('class_declaration', 'interface_declaration', 'type_alias_declaration', 'enum_declaration'):
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = self._extract_source(source_bytes, name_node)
                    qname = f"{parent_qname}.{name}" if parent_qname else name
                    sym = ParsedSymbol(
                        name=name,
                        qualified_name=qname,
                        symbol_type=SymbolType.CLASS,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        source_code=self._extract_source(source_bytes, node),
                        parent_name=parent_name
                    )
                    symbols.append(sym)
                    
                    body = node.child_by_field_name('body')
                    if body:
                        for child in body.children:
                            visit(child, name, qname)

            elif node.type in ('function_declaration', 'method_definition'):
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = self._extract_source(source_bytes, name_node)
                    sym_type = SymbolType.METHOD if node.type == 'method_definition' else SymbolType.FUNCTION
                    qname = f"{parent_qname}.{name}" if parent_qname else name
                    sym = ParsedSymbol(
                        name=name,
                        qualified_name=qname,
                        symbol_type=sym_type,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        source_code=self._extract_source(source_bytes, node),
                        parent_name=parent_name
                    )
                    symbols.append(sym)
                    
            elif node.type in ('import_statement', 'import_declaration'):
                source_node = node.child_by_field_name('source')
                if source_node:
                    target = self._extract_source(source_bytes, source_node).strip('\'"')
                    dependencies.append(ParsedDependency(
                        source_qualified_name="module",
                        target_name=target,
                        dependency_type=DependencyType.IMPORTS
                    ))
                    
            elif node.type == 'call_expression':
                func_node = node.child_by_field_name('function')
                if func_node:
                    target = self._extract_source(source_bytes, func_node)
                    dependencies.append(ParsedDependency(
                        source_qualified_name=parent_qname or "module",
                        target_name=target,
                        dependency_type=DependencyType.CALLS
                    ))
                    
            if node.type not in ('class_declaration', 'interface_declaration', 'type_alias_declaration', 'enum_declaration', 'function_declaration', 'method_definition'):
                for child in node.children:
                    visit(child, parent_name, parent_qname)

        visit(tree.root_node)
        
        return ParseResult(
            file_path=file_path,
            language=Language.TYPESCRIPT,
            symbols=symbols,
            dependencies=dependencies,
            parse_errors=parse_errors
        )
