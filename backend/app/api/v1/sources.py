from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database.session import get_db
from app.database import models as db_models

router = APIRouter(prefix="/sources", tags=["sources"])

class SourceResponse(BaseModel):
    chunk_id: int
    file_path: str
    symbol: str
    symbol_type: str
    start_line: int
    end_line: int
    source_code: str
    language: str
    github_url: Optional[str] = None

@router.get("/{chunk_id}", response_model=SourceResponse)
async def get_source(
    chunk_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(db_models.CodeChunk, db_models.CodeSymbol, db_models.File, db_models.Repository)
        .join(db_models.CodeSymbol, db_models.CodeChunk.symbol_id == db_models.CodeSymbol.id)
        .join(db_models.File, db_models.CodeSymbol.file_id == db_models.File.id)
        .join(db_models.Repository, db_models.File.repository_id == db_models.Repository.id)
        .where(db_models.CodeChunk.id == chunk_id)
    )
    row = result.first()
    if not row:
        raise HTTPException(status_code=404, detail="Source chunk not found")
    
    chunk, symbol, file, repo = row
    
    # Build GitHub deep-link URL
    github_url = None
    if repo.commit_sha:
        github_url = f"{repo.github_url}/blob/{repo.commit_sha}/{file.path}#L{symbol.start_line}-L{symbol.end_line}"
    
    return SourceResponse(
        chunk_id=chunk.id,
        file_path=file.path,
        symbol=symbol.qualified_name,
        symbol_type=symbol.symbol_type.value,
        start_line=symbol.start_line or 0,
        end_line=symbol.end_line or 0,
        source_code=symbol.source_code or chunk.content,
        language=file.language.value,
        github_url=github_url,
    )
