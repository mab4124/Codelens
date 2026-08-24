from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, BigInteger, Text, DateTime, Enum as SAEnum, JSON, ForeignKey, Float, Index
from pgvector.sqlalchemy import Vector
from datetime import datetime
import enum
from typing import Optional, List, Any

# Enums
class Language(str, enum.Enum): 
    PYTHON="python"
    JAVASCRIPT="javascript"
    TYPESCRIPT="typescript"
    UNKNOWN="unknown"

class SymbolType(str, enum.Enum): 
    FUNCTION="function"
    CLASS="class"
    METHOD="method"
    MODULE="module"
    IMPORT="import"

class DependencyType(str, enum.Enum): 
    IMPORTS="imports"
    CALLS="calls"
    INHERITS="inherits"
    REFERENCES="references"
    IMPLEMENTS="implements"

class RepositoryStatus(str, enum.Enum): 
    PENDING="pending"
    INDEXING="indexing"
    INDEXED="indexed"
    FAILED="failed"

class JobStatus(str, enum.Enum): 
    QUEUED="queued"
    RUNNING="running"
    COMPLETED="completed"
    FAILED="failed"

class Base(DeclarativeBase):
    pass

class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    github_url: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    owner: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    branch: Mapped[str] = mapped_column(String, nullable=False, default="main")
    commit_sha: Mapped[Optional[str]] = mapped_column(String)
    status: Mapped[RepositoryStatus] = mapped_column(SAEnum(RepositoryStatus), default=RepositoryStatus.PENDING)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    file_count: Mapped[int] = mapped_column(Integer, default=0)
    symbol_count: Mapped[int] = mapped_column(Integer, default=0)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    files: Mapped[List["File"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    indexing_jobs: Mapped[List["IndexingJob"]] = relationship(back_populates="repository", cascade="all, delete-orphan")


class File(Base):
    __tablename__ = "files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    repository_id: Mapped[int] = mapped_column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"))
    path: Mapped[str] = mapped_column(String, nullable=False)
    language: Mapped[Language] = mapped_column(SAEnum(Language), nullable=False)
    sha: Mapped[Optional[str]] = mapped_column(String)
    size: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    repository: Mapped[Repository] = relationship(back_populates="files")
    symbols: Mapped[List["CodeSymbol"]] = relationship(back_populates="file", cascade="all, delete-orphan")

    __table_args__ = (
        Index("uix_file_repository_path", "repository_id", "path", unique=True),
    )


class CodeSymbol(Base):
    __tablename__ = "code_symbols"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_id: Mapped[int] = mapped_column(Integer, ForeignKey("files.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    qualified_name: Mapped[str] = mapped_column(String, nullable=False)
    symbol_type: Mapped[SymbolType] = mapped_column(SAEnum(SymbolType), nullable=False)
    parent_symbol_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("code_symbols.id"))
    signature: Mapped[Optional[str]] = mapped_column(Text)
    start_line: Mapped[Optional[int]] = mapped_column(Integer)
    end_line: Mapped[Optional[int]] = mapped_column(Integer)
    source_code: Mapped[Optional[str]] = mapped_column(Text)
    docstring: Mapped[Optional[str]] = mapped_column(Text)
    decorator_list: Mapped[Any] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    file: Mapped[File] = relationship(back_populates="symbols")
    chunks: Mapped[List["CodeChunk"]] = relationship(back_populates="symbol", cascade="all, delete-orphan")
    children: Mapped[List["CodeSymbol"]] = relationship("CodeSymbol", back_populates="parent")
    parent: Mapped[Optional["CodeSymbol"]] = relationship("CodeSymbol", back_populates="children", remote_side=[id])

    source_deps: Mapped[List["Dependency"]] = relationship(
        "Dependency",
        foreign_keys="[Dependency.source_symbol_id]",
        back_populates="source_symbol",
        cascade="all, delete-orphan"
    )
    target_deps: Mapped[List["Dependency"]] = relationship(
        "Dependency",
        foreign_keys="[Dependency.target_symbol_id]",
        back_populates="target_symbol",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_code_symbols_file_id_name", "file_id", "name"),
        Index("ix_code_symbols_qualified_name", "qualified_name"),
    )


class CodeChunk(Base):
    __tablename__ = "code_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol_id: Mapped[int] = mapped_column(Integer, ForeignKey("code_symbols.id", ondelete="CASCADE"))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding = mapped_column(Vector(384))
    metadata_: Mapped[Any] = mapped_column("metadata", JSON, default=dict)
    embedding_model: Mapped[Optional[str]] = mapped_column(String)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    symbol: Mapped[CodeSymbol] = relationship(back_populates="chunks")

    __table_args__ = (
        Index("ix_code_chunks_embedding", "embedding", postgresql_using="ivfflat", postgresql_with={"lists": 100}),
    )


class Dependency(Base):
    __tablename__ = "dependencies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    repository_id: Mapped[int] = mapped_column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"))
    source_symbol_id: Mapped[int] = mapped_column(Integer, ForeignKey("code_symbols.id", ondelete="CASCADE"))
    target_symbol_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("code_symbols.id"))
    target_name: Mapped[Optional[str]] = mapped_column(String)
    dependency_type: Mapped[DependencyType] = mapped_column(SAEnum(DependencyType))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    source_symbol: Mapped[CodeSymbol] = relationship("CodeSymbol", foreign_keys=[source_symbol_id], back_populates="source_deps")
    target_symbol: Mapped[Optional[CodeSymbol]] = relationship("CodeSymbol", foreign_keys=[target_symbol_id], back_populates="target_deps")

    __table_args__ = (
        Index("uix_dep_source_target_type", "source_symbol_id", "target_name", "dependency_type", unique=True),
    )


class IndexingJob(Base):
    __tablename__ = "indexing_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    repository_id: Mapped[int] = mapped_column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"))
    status: Mapped[JobStatus] = mapped_column(SAEnum(JobStatus), default=JobStatus.QUEUED)
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    current_step: Mapped[Optional[str]] = mapped_column(String)
    error: Mapped[Optional[str]] = mapped_column(Text)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    repository: Mapped[Repository] = relationship(back_populates="indexing_jobs")
