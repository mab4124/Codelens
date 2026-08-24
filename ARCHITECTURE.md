# CodeLens Architecture

## Overview
CodeLens is a production-grade Retrieval-Augmented Generation (RAG) system specifically designed for GitHub repositories. It enables developers to query, analyze, and understand entire codebases using natural language. By combining abstract syntax tree (AST) parsing, vector search, lexical search, and advanced reranking, CodeLens grounds Large Language Models (LLMs) in the actual source code, minimizing hallucinations and providing accurate, citeable answers to complex architectural and implementation questions.

## System Architecture Diagram

```mermaid
graph TD
    User([User]) --> UI[React Frontend :3000]
    UI --> FastAPI[FastAPI Backend :8000]
    FastAPI --> |index repo| Redis[(Redis Queue)]
    FastAPI --> |query| VectorSearch[(pgvector)]
    FastAPI --> |query| LexSearch[PostgreSQL FTS]
    Redis --> Worker[RQ Worker]
    Worker --> |clone| GitHub([GitHub])
    Worker --> |parse| TreeSitter[Tree-sitter AST]
    Worker --> |embed| HuggingFace[HuggingFace Models]
    Worker --> |store| Postgres[(PostgreSQL)]
    VectorSearch --> Reranker[Cross-Encoder Reranker]
    LexSearch --> Reranker
    Reranker --> LLM[Ollama LLM]
    LLM --> FastAPI
    FastAPI --> Prometheus[(Prometheus)]
    Prometheus --> Grafana[Grafana Dashboard]
```

## Component Deep-Dives

### 1. Repository Ingestion Pipeline
- **GitHub Downloader**: Utilizes `GitPython` to clone repositories. Handles authentication via personal access tokens, isolates operations in temporary directories that are automatically cleaned up, and enforces configurable size limits to prevent out-of-memory errors.
- **Repository Scanner**: Recursively walks the file system, detecting languages based on file extensions.
- **File Filter**: Applies configurable ignore patterns (e.g., `.gitignore`, `.git/`, `node_modules/`), detects and skips binary files, and filters based on supported extensions to ensure only relevant source code is processed.

### 2. Code Intelligence Layer (Tree-sitter)
- **Why Tree-sitter over plain text**: Plain text chunking often breaks code at arbitrary points (e.g., in the middle of a function). Tree-sitter provides robust, error-tolerant AST parsing, allowing CodeLens to extract semantically meaningful boundaries (classes, functions). Regex is too fragile for nested structures.
- **Python parser**: Extracts classes, functions, methods, imports, function calls, decorators, and docstrings.
- **JavaScript/TypeScript parser**: Extracts functions, classes, exports, interfaces, enums, and type aliases.
- **ParsedSymbol**: A unified data structure representing a code entity, containing its name, type, location (line/column), raw code, and relationships.
- **Semantic chunking strategy**: Instead of fixed-size chunks, CodeLens chunks code by AST nodes (e.g., one chunk per function or class). This preserves context. Extremely large classes might be sub-chunked by their methods.

### 3. Embedding Pipeline
- **EmbeddingProvider abstraction**: An interface allowing easy swapping of embedding models (e.g., switching from local to API-based) without altering the core pipeline logic.
- **HuggingFace local model**: Default usage of `BAAI/bge-small-en-v1.5` (384 dimensions). It runs locally, eliminating API costs and privacy concerns while offering state-of-the-art retrieval performance for its size.
- **Batch processing**: Embeddings are generated in batches of 32 items to maximize CPU/GPU utilization and reduce overhead.
- **How embeddings are stored in pgvector**: Stored in a `Vector(384)` column within PostgreSQL. This allows direct integration of vector similarity searches with relational metadata queries (e.g., filtering by file path).

### 4. Database Schema
```mermaid
erDiagram
    repositories ||--o{ files : has
    repositories ||--o{ indexing_jobs : tracks
    files ||--o{ code_symbols : contains
    code_symbols ||--o{ code_chunks : chunked_into
    code_symbols ||--o{ dependencies : source_of
    code_symbols ||--o{ dependencies : target_of
    code_symbols ||--o| code_symbols : parent_of
```
- **repositories**: Stores metadata about the indexed GitHub repo (URL, branch, commit hash, status).
- **files**: Tracks individual files within a repository, including their relative paths and language.
- **indexing_jobs**: Manages the state and progress of background RQ jobs for repo ingestion.
- **code_symbols**: Represents AST-extracted entities (functions, classes) with their exact locations.
- **code_chunks**: The actual text chunks and their pgvector embeddings used for retrieval.
- **dependencies**: A directed edge table mapping relationships (e.g., `imports`, `calls`) between symbols to form a dependency graph.

### 5. Retrieval System
- **Vector search**: Utilizes pgvector's cosine similarity operator (`<=>`) with an IVFFlat index to quickly find semantically similar code chunks.
- **Lexical search**: Uses PostgreSQL's built-in full-text search (`tsvector` and `tsquery`) to match exact symbol names and keywords.
- **Why both are needed**: Vector search is great for semantic intent ("how do I authenticate"), but fails at exact matches ("AuthService" might not be semantically close to "authentication"). Lexical search fills this gap.
- **Reciprocal Rank Fusion (RRF)**: Combines results from both searches using the formula `score = 1 / (k + rank)`. This robustly merges rankings without needing to normalize disparate score scales.
- **Cross-encoder reranker**: `ms-marco-MiniLM-L-6-v2` reranks the fused top results. While bi-encoders (pgvector) independently embed the query and chunk, cross-encoders evaluate them together, capturing deep semantic interactions at the cost of higher latency (hence only applied to the top 20-50 results).

### 6. RAG Pipeline
- **Context construction**: Retrieved chunks are formatted with explicit delimiters (`BEGIN REPOSITORY EVIDENCE` / `END REPOSITORY EVIDENCE`) to clearly separate context from instructions.
- **Prompt injection defense**: Delimiters prevent the LLM from confusing user code containing malicious instructions with the actual system prompt.
- **LLM provider abstraction**: `OllamaProvider` handles communication with the local LLM, but the interface supports adding OpenAI or Anthropic later.
- **Citation extraction**: The system instructs the LLM to output citations in a specific format (e.g., `[filepath:start-end]`), which the backend parses and links to the source chunks.
- **Grounding rules**: The system prompt strictly mandates that the LLM must not invent files, functions, or features not present in the provided evidence.

### 7. Dependency Graph
- **How it's stored**: Stored in a relational `dependencies` table in PostgreSQL. While Neo4j is a dedicated graph DB, Postgres with recursive CTEs provides sufficient performance for most repo sizes without adding infrastructure complexity.
- **What types of edges**: `imports`, `calls`, `inherits`, and `references`.
- **Graph traversal functions**: APIs to fetch `get_dependencies`, `get_dependents`, `get_callers`, and `get_callees` using recursive SQL queries.
- **Use cases**: Crucial for impact analysis ("What breaks if I change this?") and understanding architecture ("How does data flow through these modules?").

### 8. Background Job System
- **Redis + RQ (Redis Queue)**: Used for asynchronous task processing.
- **Why async indexing**: Cloning and embedding a repository can take minutes. HTTP requests must be non-blocking to prevent timeouts and poor UX.
- **Job progress tracking**: Status is updated in Redis as a float (0.0 to 1.0) and polled by the frontend.
- **Error handling and retry behavior**: Jobs can fail due to network errors (GitHub rate limits). RQ handles automatic retries and dead-letter queues for failed jobs.
- **Worker invocation**: Workers run as separate processes listening to the Redis queue, allowing independent scaling from the web API.

### 9. Observability
- **Prometheus metrics**: Standardized metrics including `codelens_requests_total`, `codelens_request_latency_seconds`, `codelens_indexing_jobs_active`, and `codelens_llm_latency_seconds`.
- **Grafana dashboard layout**: Visualizes API health, retrieval latency, LLM generation time, and indexing queue depth.
- **Structured JSON logging**: Uses structured logs with unique `request_id`s to trace executions across components.
- **MLflow**: Used in development to track experiment metrics for different embedding models and chunking strategies.

### 10. Security
- **GitHub URL validation**: Strict regex validation to ensure URLs point to github.com and avoid SSRF attacks.
- **Temp directory isolation**: Cloned repos are stored in isolated `/tmp` directories unique to the job ID and deleted immediately after processing.
- **File/repo size limits**: Prevents disk exhaustion and DoS attacks via massive repos.
- **No code execution**: CodeLens only parses ASTs and reads text; it never executes the user's code.
- **Prompt injection defense**: Strict separation of system prompts and retrieved context.
- **No secrets in logs**: Redaction of GitHub tokens and sensitive environment variables before logging.

## Technology Decisions

| Technology | Alternative Considered | Why We Chose This |
|---|---|---|
| PostgreSQL+pgvector | Pinecone / Weaviate | Operational simplicity. Keeps relational metadata (files, symbols) and vectors in one DB with ACID guarantees. |
| Redis+RQ | Celery / Kafka | RQ is dramatically simpler to configure than Celery, and Kafka is overkill for our throughput needs. |
| HuggingFace local | OpenAI API | Zero cost per query, privacy-preserving, and fast enough on modern CPUs for our batch sizes. |
| Ollama | OpenAI API | Allows complete local deployment without relying on external SaaS, crucial for enterprise code privacy. |
| Tree-sitter | regex / ast module | `ast` is Python-only. Regex is inaccurate. Tree-sitter is fast, supports many languages, and handles syntax errors gracefully. |
| Alembic | Manual SQL scripts | Standardized schema migrations and version control integration for SQLAlchemy. |

## Data Flow Walkthrough

### Indexing Flow
1. **POST /api/v1/repositories/index received**: Frontend sends a GitHub URL.
2. **Repository record created**: Backend validates URL, creates a `Repository` record in Postgres, and an `IndexingJob` record.
3. **RQ job enqueued**: A job is pushed to the Redis queue with the repo ID.
4. **Worker picks up job**: The RQ worker dequeues the job and updates status to `processing`.
5. **Clone Repository**: `GitPython` clones the repo to a secure temporary directory.
6. **File Scanning**: The scanner walks the directory, applying ignore rules and building a list of target files.
7. **AST Parsing**: For each supported file, Tree-sitter parses the code into an AST and extracts `ParsedSymbol`s.
8. **Chunking**: Code is chunked semantically based on AST node boundaries.
9. **Dependency Resolution**: Intra-repo imports and calls are resolved to build the dependency graph.
10. **Embedding Generation**: Chunks are batched and passed to the HuggingFace model to generate 384-dimensional vectors.
11. **Database Insertion**: Files, symbols, chunks, embeddings, and dependencies are bulk-inserted into Postgres.
12. **Cleanup & Completion**: The temp directory is deleted, and the job status is marked as `completed` (1.0).

### Query Flow
1. **POST /api/v1/query received**: User submits a natural language question.
2. **Query embedded**: The question is passed to the embedding model (`embed_query`).
3. **Vector search**: pgvector finds the top-20 most semantically similar chunks.
4. **Lexical search**: PostgreSQL FTS finds the top-20 chunks matching exact keywords in the query.
5. **RRF fusion**: Results are combined and re-scored using Reciprocal Rank Fusion.
6. **Cross-encoder reranking**: The fused top candidates are evaluated against the query by the cross-encoder, yielding a highly accurate top-8.
7. **Context construction**: The top-8 chunks are formatted into the prompt template.
8. **LLM call**: The prompt is sent to Ollama with strict grounding instructions.
9. **Response returned**: The LLM generates the answer with citations, which the backend streams back to the frontend.

## Performance Characteristics
- **Indexing**: Processes roughly ~1000 files/min on modern CPUs, averaging ~15 symbols/file.
- **Embedding**: Batches of 32 utilizing BAAI/bge-small are highly optimized for CPU execution.
- **Vector search**: The IVFFlat index provides sub-linear search times, typically <10ms for repos under 100k files.
- **Query latency breakdown**: 
  - Embedding: ~50ms
  - Hybrid Retrieval: ~100ms
  - Reranking: ~200ms
  - LLM Generation: ~2-10s (dependent on Ollama hardware)

## Future Improvements
- **Incremental indexing**: Diff-based processing to only update modified files instead of full re-indexing.
- **Expanded language support**: Adding robust extractors for Java, Go, Rust, and C++ via Tree-sitter.
- **Repository comparison**: Cross-branch diff analysis and architecture drift detection.
- **Streaming LLM responses**: Implementing Server-Sent Events (SSE) for perceived latency reduction.
- **Architecture summary generation**: Automated high-level summaries upon ingestion.
- **Kubernetes deployment**: Helm charts for scalable, high-availability deployments.
