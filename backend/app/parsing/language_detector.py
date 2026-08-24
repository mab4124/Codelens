from pathlib import Path
from app.database.models import Language

EXTENSION_MAP = {
    '.py': Language.PYTHON,
    '.js': Language.JAVASCRIPT,
    '.jsx': Language.JAVASCRIPT,
    '.mjs': Language.JAVASCRIPT,
    '.ts': Language.TYPESCRIPT,
    '.tsx': Language.TYPESCRIPT,
}

def detect_language(file_path: Path) -> Language:
    ext = file_path.suffix.lower()
    if ext in EXTENSION_MAP:
        return EXTENSION_MAP[ext]
    raise ValueError(f"Unsupported file extension: {ext}")

def get_tree_sitter_language_name(language: Language) -> str:
    mapping = {
        Language.PYTHON: "python",
        Language.JAVASCRIPT: "javascript",
        Language.TYPESCRIPT: "typescript",
    }
    return mapping.get(language, "unknown")
