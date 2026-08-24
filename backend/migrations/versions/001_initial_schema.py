"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2026-08-16 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import pgvector.sqlalchemy

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # Enable pgvector extension
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')

    # Create Repositories
    op.create_table(
        'repositories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('github_url', sa.String(), nullable=False),
        sa.Column('owner', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('branch', sa.String(), nullable=False, server_default='main'),
        sa.Column('commit_sha', sa.String(), nullable=True),
        sa.Column('status', sa.Enum('PENDING', 'INDEXING', 'INDEXED', 'FAILED', name='repositorystatus'), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('file_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('symbol_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('chunk_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('github_url')
    )

    # Create Files
    op.create_table(
        'files',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('repository_id', sa.Integer(), nullable=False),
        sa.Column('path', sa.String(), nullable=False),
        sa.Column('language', sa.Enum('PYTHON', 'JAVASCRIPT', 'TYPESCRIPT', 'UNKNOWN', name='language'), nullable=False),
        sa.Column('sha', sa.String(), nullable=True),
        sa.Column('size', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['repository_id'], ['repositories.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('uix_file_repository_path', 'files', ['repository_id', 'path'], unique=True)

    # Create Code Symbols
    op.create_table(
        'code_symbols',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('file_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('qualified_name', sa.String(), nullable=False),
        sa.Column('symbol_type', sa.Enum('FUNCTION', 'CLASS', 'METHOD', 'MODULE', 'IMPORT', name='symboltype'), nullable=False),
        sa.Column('parent_symbol_id', sa.Integer(), nullable=True),
        sa.Column('signature', sa.Text(), nullable=True),
        sa.Column('start_line', sa.Integer(), nullable=True),
        sa.Column('end_line', sa.Integer(), nullable=True),
        sa.Column('source_code', sa.Text(), nullable=True),
        sa.Column('docstring', sa.Text(), nullable=True),
        sa.Column('decorator_list', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['file_id'], ['files.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['parent_symbol_id'], ['code_symbols.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_code_symbols_file_id_name', 'code_symbols', ['file_id', 'name'], unique=False)
    op.create_index('ix_code_symbols_qualified_name', 'code_symbols', ['qualified_name'], unique=False)
    
    # FTS column
    op.execute("ALTER TABLE code_symbols ADD COLUMN fts_vector tsvector GENERATED ALWAYS AS (to_tsvector('english', coalesce(name,'') || ' ' || coalesce(qualified_name,'') || ' ' || coalesce(signature,''))) STORED")
    op.execute("CREATE INDEX ix_code_symbols_fts_vector ON code_symbols USING gin(fts_vector)")

    # Create Code Chunks
    op.create_table(
        'code_chunks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('symbol_id', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('embedding', pgvector.sqlalchemy.Vector(dim=384), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=False),
        sa.Column('embedding_model', sa.String(), nullable=True),
        sa.Column('chunk_index', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['symbol_id'], ['code_symbols.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.execute('CREATE INDEX ix_code_chunks_embedding ON code_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)')
    op.execute('CREATE INDEX ix_code_chunks_metadata ON code_chunks USING gin (metadata)')

    # Create Dependencies
    op.create_table(
        'dependencies',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('repository_id', sa.Integer(), nullable=False),
        sa.Column('source_symbol_id', sa.Integer(), nullable=False),
        sa.Column('target_symbol_id', sa.Integer(), nullable=True),
        sa.Column('target_name', sa.String(), nullable=True),
        sa.Column('dependency_type', sa.Enum('IMPORTS', 'CALLS', 'INHERITS', 'REFERENCES', 'IMPLEMENTS', name='dependencytype'), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['repository_id'], ['repositories.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['source_symbol_id'], ['code_symbols.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['target_symbol_id'], ['code_symbols.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('uix_dep_source_target_type', 'dependencies', ['source_symbol_id', 'target_name', 'dependency_type'], unique=True)

    # Create Indexing Jobs
    op.create_table(
        'indexing_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('repository_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.Enum('QUEUED', 'RUNNING', 'COMPLETED', 'FAILED', name='jobstatus'), nullable=False),
        sa.Column('progress', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('current_step', sa.String(), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['repository_id'], ['repositories.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('repository_id')
    )


def downgrade() -> None:
    op.drop_table('indexing_jobs')
    op.drop_table('dependencies')
    op.drop_index('ix_code_chunks_metadata', table_name='code_chunks', postgresql_using='gin')
    op.drop_index('ix_code_chunks_embedding', table_name='code_chunks', postgresql_using='ivfflat')
    op.drop_table('code_chunks')
    op.drop_index('ix_code_symbols_fts_vector', table_name='code_symbols', postgresql_using='gin')
    op.drop_table('code_symbols')
    op.drop_table('files')
    op.drop_table('repositories')
    
    sa.Enum('PYTHON', 'JAVASCRIPT', 'TYPESCRIPT', 'UNKNOWN', name='language').drop(op.get_bind())
    sa.Enum('FUNCTION', 'CLASS', 'METHOD', 'MODULE', 'IMPORT', name='symboltype').drop(op.get_bind())
    sa.Enum('IMPORTS', 'CALLS', 'INHERITS', 'REFERENCES', 'IMPLEMENTS', name='dependencytype').drop(op.get_bind())
    sa.Enum('PENDING', 'INDEXING', 'INDEXED', 'FAILED', name='repositorystatus').drop(op.get_bind())
    sa.Enum('QUEUED', 'RUNNING', 'COMPLETED', 'FAILED', name='jobstatus').drop(op.get_bind())
    op.execute('DROP EXTENSION IF EXISTS vector')
