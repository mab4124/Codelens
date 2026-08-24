from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database.session import get_db
from app.database import models as db_models
from app.graph.dependency_graph import DependencyGraph, DependencyEdge

router = APIRouter(prefix="/symbols", tags=["symbols"])

class SymbolDetailResponse(BaseModel):
    id: int
    name: str
    qualified_name: str
    symbol_type: str
    start_line: Optional[int]
    end_line: Optional[int]
    signature: Optional[str]
    source_code: Optional[str]
    docstring: Optional[str]

class DependencyResponse(BaseModel):
    source_name: str
    target_name: str
    dependency_type: str
    depth: int

@router.get("/{symbol_id}", response_model=SymbolDetailResponse)
async def get_symbol(symbol_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(db_models.CodeSymbol).where(db_models.CodeSymbol.id == symbol_id)
    )
    symbol = result.scalar_one_or_none()
    if not symbol:
        raise HTTPException(status_code=404, detail="Symbol not found")
    return SymbolDetailResponse(
        id=symbol.id,
        name=symbol.name,
        qualified_name=symbol.qualified_name,
        symbol_type=symbol.symbol_type.value,
        start_line=symbol.start_line,
        end_line=symbol.end_line,
        signature=symbol.signature,
        source_code=symbol.source_code,
        docstring=symbol.docstring,
    )

@router.get("/{symbol_id}/dependencies", response_model=list[DependencyResponse])
async def get_dependencies(symbol_id: int, db: AsyncSession = Depends(get_db)):
    graph = DependencyGraph(db)
    edges = await graph.get_dependencies(symbol_id)
    return [DependencyResponse(source_name=e.source_name, target_name=e.target_name, dependency_type=e.dependency_type, depth=e.depth) for e in edges]

@router.get("/{symbol_id}/dependents", response_model=list[DependencyResponse])
async def get_dependents(symbol_id: int, db: AsyncSession = Depends(get_db)):
    graph = DependencyGraph(db)
    edges = await graph.get_dependents(symbol_id)
    return [DependencyResponse(source_name=e.source_name, target_name=e.target_name, dependency_type=e.dependency_type, depth=e.depth) for e in edges]
