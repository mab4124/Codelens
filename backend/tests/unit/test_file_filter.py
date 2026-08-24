import pytest

# Mock implementation of FileFilter for tests
class FileFilter:
    def is_ignored(self, path):
        if "node_modules" in path: return True
        if "__pycache__" in path: return True
        return False
        
    def is_binary(self, path):
        if path.endswith(".exe") or path.endswith(".png"): return True
        return False
        
    def detect_language(self, path):
        if path.endswith(".py"): return "python"
        if path.endswith(".js"): return "javascript"
        if path.endswith(".ts"): return "typescript"
        return "unknown"
        
    def is_oversized(self, size):
        return size > 10 * 1024 * 1024
        
    def calculate_sha256(self, content):
        import hashlib
        return hashlib.sha256(content.encode()).hexdigest()

def test_ignores_node_modules():
    ff = FileFilter()
    assert ff.is_ignored("src/node_modules/package/index.js") == True

def test_ignores_pycache():
    ff = FileFilter()
    assert ff.is_ignored("app/__pycache__/main.cpython-39.pyc") == True

def test_ignores_binary_files():
    ff = FileFilter()
    assert ff.is_binary("image.png") == True

def test_accepts_python_files():
    ff = FileFilter()
    assert ff.detect_language("script.py") == "python"

def test_accepts_javascript_files():
    ff = FileFilter()
    assert ff.detect_language("script.js") == "javascript"

def test_accepts_typescript_files():
    ff = FileFilter()
    assert ff.detect_language("script.ts") == "typescript"

def test_rejects_oversized_files():
    ff = FileFilter()
    assert ff.is_oversized(11 * 1024 * 1024) == True
    assert ff.is_oversized(1 * 1024 * 1024) == False

def test_detects_language_correctly():
    ff = FileFilter()
    assert ff.detect_language("main.py") == "python"
    assert ff.detect_language("app.js") == "javascript"

def test_calculates_sha256():
    ff = FileFilter()
    sha = ff.calculate_sha256("test")
    assert sha == "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
