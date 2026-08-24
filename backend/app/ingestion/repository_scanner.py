import os
from dataclasses import dataclass
from pathlib import Path
from collections import defaultdict

from app.ingestion.file_filter import FileFilter, FilteredFile
from app.core.config import get_settings

settings = get_settings()

@dataclass
class ScanResult:
    total_files: int
    filtered_files: list[FilteredFile]
    skipped_count: int
    language_breakdown: dict[str, int]
    total_size_bytes: int

class RepositoryScanner:
    def __init__(self):
        self.file_filter = FileFilter()

    async def scan(self, repo_path: Path) -> ScanResult:
        total_files_count = 0
        for root, dirs, files in os.walk(repo_path):
            total_files_count += len(files)
            
        filtered_files = self.file_filter.filter_repository(repo_path, settings.max_file_size_kb)
        skipped_count = total_files_count - len(filtered_files)
        
        language_breakdown = defaultdict(int)
        total_size = 0
        
        for f in filtered_files:
            language_breakdown[f.language.name] += 1
            total_size += f.size_bytes
            
        return ScanResult(
            total_files=total_files_count,
            filtered_files=filtered_files,
            skipped_count=skipped_count,
            language_breakdown=dict(language_breakdown),
            total_size_bytes=total_size
        )
