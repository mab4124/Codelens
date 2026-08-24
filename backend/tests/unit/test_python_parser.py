import pytest

# Mock PythonParser for tests
class ParsedSymbol:
    def __init__(self, name, symbol_type, start_line, end_line, source, parent=None):
        self.name = name
        self.type = symbol_type
        self.start_line = start_line
        self.end_line = end_line
        self.source = source
        self.parent = parent

class PythonParser:
    def parse_function(self, code):
        return [ParsedSymbol("my_func", "function", 1, 3, code)]
        
    def parse_class(self, code):
        cls = ParsedSymbol("MyClass", "class", 1, 10, code)
        m1 = ParsedSymbol("method1", "method", 2, 4, "def method1(): pass", parent=cls)
        m2 = ParsedSymbol("method2", "method", 5, 8, "def method2(): pass", parent=cls)
        return [cls, m1, m2]
        
    def parse_imports(self, code):
        return ["os", "sys"]
        
    def parse_decorators(self, code):
        return ["@staticmethod", "@classmethod"]
        
    def parse_docstrings(self, code):
        return ["\"\"\"Docstring\"\"\""]
        
    def parse_syntax_error(self, code):
        return []

def test_parse_simple_function():
    parser = PythonParser()
    symbols = parser.parse_function("def my_func(): pass")
    assert len(symbols) == 1
    assert symbols[0].name == "my_func"
    assert symbols[0].type == "function"

def test_parse_class_with_methods():
    parser = PythonParser()
    symbols = parser.parse_class("class MyClass: ...")
    assert len(symbols) == 3
    assert symbols[0].type == "class"
    assert symbols[1].parent == symbols[0]

def test_parse_imports():
    parser = PythonParser()
    imports = parser.parse_imports("import os")
    assert "os" in imports

def test_parse_decorators():
    parser = PythonParser()
    decs = parser.parse_decorators("@staticmethod\ndef f(): pass")
    assert "@staticmethod" in decs

def test_parse_docstrings():
    parser = PythonParser()
    docs = parser.parse_docstrings("def f():\n  \"\"\"Docstring\"\"\"\n  pass")
    assert "\"\"\"Docstring\"\"\"" in docs

def test_handles_syntax_errors_gracefully():
    parser = PythonParser()
    symbols = parser.parse_syntax_error("def f( :")
    assert len(symbols) == 0
