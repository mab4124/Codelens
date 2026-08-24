import tree_sitter_python as tspython
from tree_sitter import Language as TSLanguage, Parser, Node

from app.database.models import Language, SymbolType, DependencyType
from app.parsing.parsers.base import BaseParser, ParseResult, ParsedSymbol, ParsedDependency
from app.core.logging import get_logger

logger = get_logger(__name__)
PY_LANGUAGE = TSLanguage(tspython.language())

class PythonParser(BaseParser):
    def __init__(self):
        self.parser = Parser()
        self.parser.language = PY_LANGUAGE

    def _extract_source(self, source_bytes: bytes, node: Node) -> str:
        return source_bytes[node.start_byte:node.end_byte].decode('utf-8', errors='replace')

    def _get_docstring(self, source_bytes: bytes, node: Node) -> str | None:
        if node.type in ('function_definition', 'class_definition'):
            body = node.child_by_field_name('body')
            if body and body.child_count > 0:
                first_stmt = body.children[0]
                if first_stmt.type == 'expression_statement':
                    first_expr = first_stmt.children[0]
                    if first_expr.type == 'string':
                        return self._extract_source(source_bytes, first_expr).strip('\'"')
        return None

    def _get_signature(self, source_bytes: bytes, node: Node) -> str | None:
        if node.type == 'function_definition':
            params_node = node.child_by_field_name('parameters')
            if params_node:
                return self._extract_source(source_bytes, params_node)
        elif node.type == 'class_definition':
            bases_node = node.child_by_field_name('superclasses')
            if bases_node:
                return self._extract_source(source_bytes, bases_node)
        return None

    def parse(self, source_code: str, file_path: str) -> ParseResult:
        symbols = []
        dependencies = []
        parse_errors = []
        
        source_bytes = source_code.encode('utf-8')
        tree = self.parser.parse(source_bytes)
        
        if tree.root_node.has_error:
            parse_errors.append("Syntax error(s) found in tree.")

        def visit(node: Node, parent_name: str | None = None, parent_qname: str | None = None):
            if node.type == 'class_definition':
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
                        signature=self._get_signature(source_bytes, node),
                        docstring=self._get_docstring(source_bytes, node),
                        parent_name=parent_name
                    )
                    symbols.append(sym)
                    
                    body = node.child_by_field_name('body')
                    if body:
                        for child in body.children:
                            visit(child, name, qname)

            elif node.type == 'function_definition':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = self._extract_source(source_bytes, name_node)
                    sym_type = SymbolType.METHOD if parent_name else SymbolType.FUNCTION
                    qname = f"{parent_qname}.{name}" if parent_qname else name
                    sym = ParsedSymbol(
                        name=name,
                        qualified_name=qname,
                        symbol_type=sym_type,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        source_code=self._extract_source(source_bytes, node),
                        signature=self._get_signature(source_bytes, node),
                        docstring=self._get_docstring(source_bytes, node),
                        parent_name=parent_name
                    )
                    symbols.append(sym)
                    
            elif node.type in ('import_statement', 'import_from_statement'):
                if node.type == 'import_statement':
                    for child in node.children:
                        if child.type == 'dotted_name':
                            target = self._extract_source(source_bytes, child)
                            dependencies.append(ParsedDependency(
                                source_qualified_name="module",
                                target_name=target,
                                dependency_type=DependencyType.IMPORTS
                            ))
                elif node.type == 'import_from_statement':
                    module_name_node = node.child_by_field_name('module_name')
                    if module_name_node:
                        target = self._extract_source(source_bytes, module_name_node)
                        dependencies.append(ParsedDependency(
                            source_qualified_name="module",
                            target_name=target,
                            dependency_type=DependencyType.IMPORTS
                        ))
                        
            elif node.type == 'call':
                func_node = node.child_by_field_name('function')
                if func_node:
                    target = self._extract_source(source_bytes, func_node)
                    dependencies.append(ParsedDependency(
                        source_qualified_name=parent_qname or "module",
                        target_name=target,
                        dependency_type=DependencyType.CALLS
                    ))
                    
            if node.type not in ('class_definition', 'function_definition'):
                for child in node.children:
                    visit(child, parent_name, parent_qname)

        visit(tree.root_node)
        
        return ParseResult(
            file_path=file_path,
            language=Language.PYTHON,
            symbols=symbols,
            dependencies=dependencies,
            parse_errors=parse_errors
        )
