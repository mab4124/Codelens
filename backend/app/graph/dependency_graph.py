from dataclasses import dataclass
from typing import Optional
from sqlalchemy import text
from app.database.session import AsyncSession

@dataclass
class DependencyEdge:
    source_symbol_id: int
    source_name: str
    target_symbol_id: Optional[int]
    target_name: str
    dependency_type: str
    depth: int = 0

class DependencyGraph:
    def __init__(self, db: AsyncSession):
        self.db = db
        
    async def get_dependencies(self, symbol_id: int) -> list[DependencyEdge]:
        sql = """
        SELECT source_symbol_id, source_name, target_symbol_id, target_name, dependency_type
        FROM symbol_dependencies
        WHERE source_symbol_id = :symbol_id
        """
        result = await self.db.execute(text(sql), {"symbol_id": symbol_id})
        return [DependencyEdge(**row._mapping, depth=1) for row in result.fetchall()]
        
    async def get_dependents(self, symbol_id: int) -> list[DependencyEdge]:
        sql = """
        SELECT source_symbol_id, source_name, target_symbol_id, target_name, dependency_type
        FROM symbol_dependencies
        WHERE target_symbol_id = :symbol_id
        """
        result = await self.db.execute(text(sql), {"symbol_id": symbol_id})
        return [DependencyEdge(**row._mapping, depth=1) for row in result.fetchall()]
        
    async def get_callers(self, symbol_id: int) -> list[DependencyEdge]:
        sql = """
        SELECT source_symbol_id, source_name, target_symbol_id, target_name, dependency_type
        FROM symbol_dependencies
        WHERE target_symbol_id = :symbol_id AND dependency_type = 'call'
        """
        result = await self.db.execute(text(sql), {"symbol_id": symbol_id})
        return [DependencyEdge(**row._mapping, depth=1) for row in result.fetchall()]
        
    async def get_callees(self, symbol_id: int) -> list[DependencyEdge]:
        sql = """
        SELECT source_symbol_id, source_name, target_symbol_id, target_name, dependency_type
        FROM symbol_dependencies
        WHERE source_symbol_id = :symbol_id AND dependency_type = 'call'
        """
        result = await self.db.execute(text(sql), {"symbol_id": symbol_id})
        return [DependencyEdge(**row._mapping, depth=1) for row in result.fetchall()]
        
    async def get_transitive_dependents(self, symbol_id: int, max_depth: int = 3) -> list[DependencyEdge]:
        sql = """
        WITH RECURSIVE deps AS (
            SELECT source_symbol_id, source_name, target_symbol_id, target_name, dependency_type, 1 AS depth
            FROM symbol_dependencies
            WHERE target_symbol_id = :symbol_id
            
            UNION ALL
            
            SELECT d.source_symbol_id, d.source_name, d.target_symbol_id, d.target_name, d.dependency_type, r.depth + 1
            FROM symbol_dependencies d
            JOIN deps r ON d.target_symbol_id = r.source_symbol_id
            WHERE r.depth < :max_depth
        )
        SELECT * FROM deps
        """
        result = await self.db.execute(text(sql), {"symbol_id": symbol_id, "max_depth": max_depth})
        return [DependencyEdge(**row._mapping) for row in result.fetchall()]
