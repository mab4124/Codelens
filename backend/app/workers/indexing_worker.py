import asyncio
import traceback
import shutil
from datetime import datetime
from pathlib import Path

from rq import Queue, Worker
from redis import Redis
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.database import models as db_models
from app.embeddings.huggingface_provider import get_embedding_provider
from app.ingestion.github_downloader import GitHubDownloader
from app.ingestion.repository_scanner import RepositoryScanner
from app.parsing.tree_sitter_parser import TreeSitterParser
from app.chunking.semantic_chunker import SemanticChunker

settings = get_settings()
logger = get_logger(__name__)

def run_indexing_job(repository_id: int) -> None:
    """
    Main job function called by RQ worker.
    Steps: clone → scan → parse → chunk → embed → store
    """
    # Use sync DB engine (worker is synchronous)
    sync_url = settings.database_sync_url
    engine = create_engine(sync_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    job_record = db.query(db_models.IndexingJob).filter(db_models.IndexingJob.repository_id == repository_id).order_by(db_models.IndexingJob.created_at.desc()).first()
    repo = db.query(db_models.Repository).filter(db_models.Repository.id == repository_id).first()
    
    if not repo or not job_record:
        logger.error(f"Repository or job not found for id: {repository_id}")
        db.close()
        return

    try:
        # 1. Update job status to RUNNING
        job_record.status = db_models.JobStatus.RUNNING
        job_record.started_at = datetime.utcnow()
        job_record.current_step = "Cloning repository"
        repo.status = db_models.RepositoryStatus.INDEXING
        db.commit()

        # 2. Clone repo with GitHubDownloader (async → sync wrapper)
        downloader = GitHubDownloader()
        repo_info = asyncio.run(downloader.clone(repo.github_url, repo.branch))
        repo.commit_sha = repo_info.commit_sha
        repo_path = repo_info.local_path
        db.commit()

        # 3. Scan files
        job_record.current_step = "Scanning files"
        db.commit()

        # Delete old files for this repo before re-indexing (handles re-index case)
        old_files = db.query(db_models.File).filter(db_models.File.repository_id == repo.id).all()
        for f in old_files:
            db.delete(f)
        db.commit()

        scanner = RepositoryScanner()
        scan_result = asyncio.run(scanner.scan(repo_path))
        filtered_files = scan_result.filtered_files

        file_records = []
        for f in filtered_files:
            fr = db_models.File(
                repository_id=repo.id,
                path=f.relative_path,
                language=f.language,
                size=f.size_bytes,
                sha=f.sha256,
            )
            db.add(fr)
            file_records.append((fr, f))
        db.commit()
        repo.file_count = len(filtered_files)
        db.commit()

        # 4. Parse each file and extract symbols
        job_record.current_step = "Parsing files and extracting symbols"
        db.commit()
        parser = TreeSitterParser()
        chunker = SemanticChunker()

        all_chunks: list[dict] = []
        symbol_count = 0

        for file_record, file_info in file_records:
            try:
                parse_result = parser.parse_file(file_info.path, file_info.language)
            except Exception as parse_err:
                logger.warning(f"Parse error in {file_info.relative_path}: {parse_err}")
                continue

            # Build symbol records
            symbol_id_map: dict[str, int] = {}
            for sym in parse_result.symbols:
                sr = db_models.CodeSymbol(
                    file_id=file_record.id,
                    name=sym.name,
                    qualified_name=sym.qualified_name,
                    symbol_type=db_models.SymbolType(sym.symbol_type.value),
                    start_line=sym.start_line,
                    end_line=sym.end_line,
                    source_code=sym.source_code,
                    signature=sym.signature,
                    docstring=sym.docstring,
                    decorator_list=sym.decorator_list,
                )
                db.add(sr)
                db.flush()  # get sr.id
                symbol_id_map[sym.qualified_name] = sr.id
                symbol_count += 1
            db.commit()

            # Build dependency records
            for dep in parse_result.dependencies:
                d = db_models.Dependency(
                    repository_id=repo.id,
                    source_symbol_id=symbol_id_map.get(dep.source_qualified_name, 0),
                    target_name=dep.target_name,
                    dependency_type=db_models.DependencyType(dep.dependency_type.value),
                )
                if d.source_symbol_id:
                    db.add(d)
            db.commit()

            # Chunk all symbols
            chunk_data_list = chunker.chunk_parse_result(parse_result)
            for cd in chunk_data_list:
                sym_id = symbol_id_map.get(cd.symbol_qualified_name)
                if sym_id:
                    all_chunks.append({"symbol_id": sym_id, "content": cd.content})

        repo.symbol_count = symbol_count
        db.commit()

        # 5. Generate embeddings in batches
        job_record.current_step = "Generating embeddings"
        db.commit()
        provider = get_embedding_provider()
        batch_size = 32
        total = len(all_chunks)

        for i in range(0, total, batch_size):
            batch = all_chunks[i : i + batch_size]
            texts = [c["content"] for c in batch]
            # embed_documents is async — run synchronously
            embeddings = asyncio.run(provider.embed_documents(texts))

            for chunk_data, emb in zip(batch, embeddings):
                cr = db_models.CodeChunk(
                    symbol_id=chunk_data["symbol_id"],
                    content=chunk_data["content"],
                    embedding=emb,
                    embedding_model=settings.embedding_model,
                )
                db.add(cr)
            db.commit()

            if total > 0:
                job_record.progress = min((i + len(batch)) / total, 1.0)
                db.commit()

        # 6. Finalize
        repo.chunk_count = total
        repo.status = db_models.RepositoryStatus.INDEXED
        job_record.status = db_models.JobStatus.COMPLETED
        job_record.current_step = "Done"
        job_record.progress = 1.0
        job_record.completed_at = datetime.utcnow()
        db.commit()

        # Cleanup
        downloader.cleanup(repo_path)

    except Exception as e:
        logger.error(f"Error in indexing job: {e}")
        logger.error(traceback.format_exc())
        job_record.status = db_models.JobStatus.FAILED
        job_record.error = str(e)
        job_record.completed_at = datetime.utcnow()
        repo.status = db_models.RepositoryStatus.FAILED
        db.commit()

    finally:
        db.close()


def enqueue_indexing_job(repository_id: int) -> str:
    """Enqueue job, return job_id"""
    redis_conn = Redis.from_url(settings.redis_url)
    q = Queue('codelens', connection=redis_conn)
    job = q.enqueue(run_indexing_job, repository_id)
    return job.id


if __name__ == "__main__":
    # Start worker: python -m app.workers.indexing_worker
    redis_conn = Redis.from_url(settings.redis_url)
    worker = Worker([Queue('codelens', connection=redis_conn)], connection=redis_conn)
    worker.work()
