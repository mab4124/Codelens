from typing import AsyncGenerator, Generator
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import get_settings

settings = get_settings()

# --- Async engine (FastAPI endpoints) ---
async_engine = create_async_engine(settings.database_url, echo=settings.debug)
async_session_factory = async_sessionmaker(async_engine, expire_on_commit=False)

# --- Sync engine (RQ workers) ---
sync_engine = create_engine(settings.database_sync_url, echo=settings.debug)
SyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session

def get_sync_db() -> Generator[Session, None, None]:
    db = SyncSessionLocal()
    try:
        yield db
    finally:
        db.close()

async def init_db():
    """Create all tables (dev only - use alembic in prod)"""
    from app.database.models import Base
    async with async_engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text("""
            ALTER TABLE code_symbols 
            ADD COLUMN IF NOT EXISTS fts_vector tsvector 
            GENERATED ALWAYS AS (to_tsvector('english', coalesce(name,'') || ' ' || coalesce(qualified_name,'') || ' ' || coalesce(signature,''))) STORED;
        """))
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_code_symbols_fts_vector ON code_symbols USING gin(fts_vector);
        """))

engine = async_engine
