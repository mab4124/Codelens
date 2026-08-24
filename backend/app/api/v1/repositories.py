import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from pydantic import BaseModel, ConfigDict, field_validator
from datetime import datetime

from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.session import get_db
from app.database import models as db_models
from app.workers.indexing_worker import enqueue_indexing_job

logger = get_logger(__name__)
settings = get_settings()
router = APIRouter(prefix="/repositories", tags=["repositories"])

GITHUB_URL_PATTERN = re.compile(
    r'^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(\.git)?/?$'
)

class IndexRepositoryRequest(BaseModel):
    github_url: str
    branch: str = "main"

    @field_validator('github_url')
    @classmethod
    def validate_github_url(cls, v: str) -> str:
        if not GITHUB_URL_PATTERN.match(v):
            raise ValueError('Must be a valid GitHub URL (https://github.com/owner/repo)')
        return v.rstrip('/')

class IndexRepositoryResponse(BaseModel):
    job_id: str
    repository_id: int
    status: str

class RepositoryResponse(BaseModel):
    id: int
    github_url: str
    owner: str
    name: str
    branch: str
    commit_sha: Optional[str] = None
    status: str
    file_count: int
    symbol_count: int
    chunk_count: int
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class FileResponse(BaseModel):
    id: int
    path: str
    language: str
    size: int
    model_config = ConfigDict(from_attributes=True)

class SymbolResponse(BaseModel):
    id: int
    name: str
    qualified_name: str
    symbol_type: str
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    signature: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class JobStatusResponse(BaseModel):
    job_id: str
    repository_id: int
    status: str
    progress: float
    current_step: Optional[str] = None
    error: Optional[str] = None

@router.post("/index", response_model=IndexRepositoryResponse, status_code=202)
async def index_repository(
    request: IndexRepositoryRequest,
    db: AsyncSession = Depends(get_db)
):
    m = GITHUB_URL_PATTERN.match(request.github_url)
    owner, name = m.group(1), m.group(2)

    # Upsert repository
    result = await db.execute(
        select(db_models.Repository).where(
            db_models.Repository.github_url == request.github_url,
            db_models.Repository.branch == request.branch,
        )
    )
    repo = result.scalar_one_or_none()

    if not repo:
        repo = db_models.Repository(
            github_url=request.github_url,
            owner=owner,
            name=name,
            branch=request.branch,
            status=db_models.RepositoryStatus.PENDING,
        )
        db.add(repo)
    else:
        repo.status = db_models.RepositoryStatus.PENDING

    await db.commit()
    await db.refresh(repo)

    # Create indexing job record
    job_record = db_models.IndexingJob(
        repository_id=repo.id,
        status=db_models.JobStatus.QUEUED,
        progress=0.0,
    )
    db.add(job_record)
    await db.commit()
    await db.refresh(job_record)

    # Enqueue background job (pass repo.id; worker loads job by repo_id)
    rq_job_id = enqueue_indexing_job(repo.id)
    logger.info(f"Enqueued indexing job {rq_job_id} for repo {repo.id}")

    return IndexRepositoryResponse(
        job_id=rq_job_id,
        repository_id=repo.id,
        status=repo.status.value,
    )

@router.get("", response_model=list[RepositoryResponse])
async def list_repositories(
    skip: int = 0, limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(db_models.Repository).offset(skip).limit(limit))
    return result.scalars().all()

@router.get("/{repository_id}", response_model=RepositoryResponse)
async def get_repository(
    repository_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(db_models.Repository).where(db_models.Repository.id == repository_id)
    )
    repo = result.scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return repo

@router.get("/{repository_id}/status", response_model=JobStatusResponse)
async def get_repository_status(
    repository_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(db_models.IndexingJob)
        .where(db_models.IndexingJob.repository_id == repository_id)
        .order_by(db_models.IndexingJob.created_at.desc())
        .limit(1)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="No indexing job found")
    return JobStatusResponse(
        job_id=str(job.id),
        repository_id=job.repository_id,
        status=job.status.value,
        progress=job.progress,
        current_step=job.current_step,
        error=job.error,
    )

@router.get("/{repository_id}/files", response_model=list[FileResponse])
async def get_repository_files(
    repository_id: int,
    language: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    q = select(db_models.File).where(db_models.File.repository_id == repository_id)
    if language:
        q = q.where(db_models.File.language == language)
    result = await db.execute(q.offset(skip).limit(limit))
    return result.scalars().all()

@router.get("/{repository_id}/symbols", response_model=list[SymbolResponse])
async def get_repository_symbols(
    repository_id: int,
    symbol_type: Optional[str] = None,
    language: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    q = (
        select(db_models.CodeSymbol)
        .join(db_models.File)
        .where(db_models.File.repository_id == repository_id)
    )
    if symbol_type:
        q = q.where(db_models.CodeSymbol.symbol_type == symbol_type)
    if language:
        q = q.where(db_models.File.language == language)
    if search:
        q = q.where(db_models.CodeSymbol.name.ilike(f"%{search}%"))
    result = await db.execute(q.offset(skip).limit(limit))
    return result.scalars().all()
