import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.database.models import Language

DEFAULT_IGNORE_DIRS = {
    '.git', 'node_modules', '__pycache__', '.venv', 'venv', 'env',
    'dist', 'build', 'coverage', 'target', 'vendor', '.pytest_cache',
    '.mypy_cache', '.ruff_cache', 'htmlcov', '.eggs', '*.egg-info',
    'mlruns', '.mlflow'
}

DEFAULT_IGNORE_EXTENSIONS = {
    '.exe', '.dll', '.so', '.dylib', '.bin', '.obj', '.o',
    '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico', '.mp4', '.mp3',
    '.zip', '.tar', '.gz', '.bz2', '.rar', '.7z',
    '.lock',
    '.pyc', '.pyo', '.class',
    '.pdf', '.docx', '.xlsx',
    '.sqlite', '.db',
}

DEFAULT_IGNORE_FILES = {
    'package-lock.json', 'yarn.lock', 'Pipfile.lock', 'poetry.lock',
    'Cargo.lock', 'composer.lock', '.DS_Store', 'Thumbs.db'
}

SUPPORTED_EXTENSIONS = {
    '.py': Language.PYTHON,
    '.js': Language.JAVASCRIPT, 
    '.jsx': Language.JAVASCRIPT, 
    '.mjs': Language.JAVASCRIPT,
    '.ts': Language.TYPESCRIPT, 
    '.tsx': Language.TYPESCRIPT,
}

@dataclass
class FilteredFile:
    path: Path
    relative_path: str
    language: Language
    size_bytes: int
    sha256: str

class FileFilter:
    def should_ignore_dir(self, dir_name: str) -> bool:
        return dir_name in DEFAULT_IGNORE_DIRS or dir_name.endswith('.egg-info')

    def should_ignore_file(self, file_path: Path, max_size_kb: int) -> bool:
        if file_path.name in DEFAULT_IGNORE_FILES:
            return True
        if file_path.suffix.lower() in DEFAULT_IGNORE_EXTENSIONS:
            return True
        
        try:
            if file_path.stat().st_size > max_size_kb * 1024:
                return True
        except OSError:
            return True
            
        return False

    def is_binary_file(self, file_path: Path) -> bool:
        try:
            with open(file_path, 'rb') as f:
                chunk = f.read(8192)
                return b'\0' in chunk
        except Exception:
            return True

    def get_language(self, file_path: Path) -> Optional[Language]:
        return SUPPORTED_EXTENSIONS.get(file_path.suffix.lower())

    def filter_repository(self, repo_path: Path, max_size_kb: int = 1000) -> list[FilteredFile]:
        filtered_files = []
        for root, dirs, files in os.walk(repo_path):
            dirs[:] = [d for d in dirs if not self.should_ignore_dir(d)]
            
            for file in files:
                file_path = Path(root) / file
                if not file_path.is_file() or file_path.is_symlink():
                    continue
                    
                if self.should_ignore_file(file_path, max_size_kb):
                    continue
                    
                language = self.get_language(file_path)
                if not language:
                    continue
                    
                if self.is_binary_file(file_path):
                    continue
                    
                try:
                    size_bytes = file_path.stat().st_size
                    with open(file_path, 'rb') as f:
                        file_hash = hashlib.sha256(f.read()).hexdigest()
                        
                    filtered_files.append(FilteredFile(
                        path=file_path,
                        relative_path=str(file_path.relative_to(repo_path).as_posix()),
                        language=language,
                        size_bytes=size_bytes,
                        sha256=file_hash
                    ))
                except Exception:
                    pass
                    
        return filtered_files
