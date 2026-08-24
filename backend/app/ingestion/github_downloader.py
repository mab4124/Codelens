import os
import shutil
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple
import git

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.exceptions import InvalidGitHubURLError, CloneError

settings = get_settings()
logger = get_logger(__name__)

@dataclass
class RepositoryInfo:
    github_url: str
    owner: str
    name: str
    branch: str
    commit_sha: str
    local_path: Path
    size_mb: float

class GitHubDownloader:
    def __init__(self):
        self.cloned_paths: list[Path] = []
        self.tmp_dir = Path(settings.tmp_repos_dir)
        self.tmp_dir.mkdir(parents=True, exist_ok=True)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        for path in self.cloned_paths:
            self.cleanup(path)

    def validate_url(self, url: str) -> Tuple[str, str]:
        try:
            parsed = urllib.parse.urlparse(url)
            if parsed.netloc != "github.com":
                raise InvalidGitHubURLError(f"Invalid domain in GitHub URL: {url}")
            
            parts = [p for p in parsed.path.split('/') if p]
            if len(parts) < 2:
                raise InvalidGitHubURLError(f"Invalid GitHub URL structure: {url}")
            
            owner = parts[0]
            name = parts[1]
            if name.endswith('.git'):
                name = name[:-4]
                
            return owner, name
        except Exception as e:
            if isinstance(e, InvalidGitHubURLError):
                raise
            raise InvalidGitHubURLError(f"Could not parse GitHub URL {url}: {e}")

    async def clone(self, github_url: str, branch: str = "main") -> RepositoryInfo:
        owner, name = self.validate_url(github_url)
        timestamp = int(time.time())
        local_path = self.tmp_dir / f"{owner}_{name}_{timestamp}"
        
        try:
            clone_url = github_url
            if settings.github_token:
                parsed = urllib.parse.urlparse(github_url)
                clone_url = f"https://{settings.github_token}@{parsed.netloc}{parsed.path}"

            repo = git.Repo.clone_from(clone_url, local_path, branch=branch, depth=1)
            commit_sha = repo.head.commit.hexsha
            self.cloned_paths.append(local_path)
            
            size_bytes = sum(f.stat().st_size for f in local_path.rglob('*') if f.is_file())
            size_mb = size_bytes / (1024 * 1024)
            
            if size_mb > settings.max_repo_size_mb:
                self.cleanup(local_path)
                raise CloneError(f"Repository size ({size_mb:.2f} MB) exceeds maximum allowed ({settings.max_repo_size_mb} MB)")
                
            return RepositoryInfo(
                github_url=github_url,
                owner=owner,
                name=name,
                branch=branch,
                commit_sha=commit_sha,
                local_path=local_path,
                size_mb=size_mb
            )
            
        except git.GitCommandError as e:
            if local_path.exists():
                self.cleanup(local_path)
            raise CloneError(f"Failed to clone repository: {str(e)}")
        except Exception as e:
            if local_path.exists():
                self.cleanup(local_path)
            raise CloneError(f"Unexpected error during clone: {str(e)}")

    async def get_default_branch(self, owner: str, name: str) -> str:
        return "main"

    def cleanup(self, local_path: Path):
        try:
            if local_path.exists() and local_path.is_dir():
                def remove_readonly(func, path, excinfo):
                    os.chmod(path, 0o777)
                    func(path)
                shutil.rmtree(local_path, onerror=remove_readonly)
        except Exception as e:
            logger.error(f"Failed to cleanup repository at {local_path}: {e}")
