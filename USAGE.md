# CodeLens — Usage Guide

## Prerequisites

### Install Ollama (for local LLM)
1. Download from https://ollama.ai
2. Install and start: `ollama serve`
3. Pull the code model: `ollama pull codellama`
   - Alternatives: `ollama pull llama3.2`, `ollama pull deepseek-coder`

### Install Docker Desktop
- Download from https://docker.com
- Make sure Docker is running before starting CodeLens

## Quick Start (5 minutes)

```bash
# 1. Clone CodeLens
git clone https://github.com/YOUR_USERNAME/codelens
cd codelens

# 2. Copy config
cp .env.example .env

# 3. Start the stack
docker compose up --build

# 4. Visit the UI
open http://localhost:3000
```

## Indexing a Repository

### Via UI
1. Go to http://localhost:3000
2. Paste a GitHub URL: `https://github.com/pallets/flask`
3. Click "Index Repository"
4. Watch the progress bar — indexing takes 1-5 minutes depending on repo size
5. When complete, click "Ask a Question"

### Via API
```bash
curl -X POST http://localhost:8000/api/v1/repositories/index \
  -H 'Content-Type: application/json' \
  -d '{"github_url": "https://github.com/pallets/flask", "branch": "main"}'
```
Response:
```json
{"job_id": "abc123", "repository_id": 1, "status": "pending"}
```

### Check Status
```bash
curl http://localhost:8000/api/v1/repositories/1/status
```

## Asking Questions

### Via UI
- Navigate to a repository → click "Ask a Question"
- Type your question and press ⌘+Enter (or click the button)
- Answers include:
  - The AI response with inline citations like `[src/app.py:42-67]`
  - Source cards on the right (click to view code)
  - Latency and retrieval method shown

### Via API
```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H 'Content-Type: application/json' \
  -d '{
    "repository_id": 1,
    "question": "Where is authentication implemented?",
    "top_k": 8,
    "use_reranker": true
  }'
```

### Example Questions

**Code Lookup**
```
Where is JWT token generation implemented?
Find all database connection setup code
Where is the middleware configured?
```

**Architecture**
```
How does authentication work end-to-end?
What is the request lifecycle for /api/login?
How are errors handled globally?
```

**Dependency**
```
Which services depend on UserRepository?
What imports AuthService?
What does PaymentService call?
```

**Impact Analysis**
```
What would break if I changed the User model?
Which files would need to change to add a new API endpoint?
```

**Explanation**
```
Explain what AuthService.authenticate does
What does the background task worker do?
```

## Understanding the Response

### Citations
Every factual claim should have a citation:
```
The JWT token is generated in [src/security/jwt.py:21-38] using the HS256 algorithm.
```

### Confidence Levels
The LLM is instructed to label claims:
- `[OBSERVED]` — directly seen in the code
- `[INFERRED]` — reasonable inference from code patterns  
- `[UNCERTAIN]` — not clearly shown in retrieved evidence

### When CodeLens Says "I Don't Know"
If the retrieved code doesn't answer your question, CodeLens will say so explicitly rather than hallucinating. Try:
- Rephrasing the question with exact symbol names
- Making sure the repository is fully indexed (check status)
- Asking a more specific question

## API Reference

### Full API docs at: http://localhost:8000/docs

### Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/v1/repositories/index | Index a GitHub repo |
| GET | /api/v1/repositories | List all indexed repos |
| GET | /api/v1/repositories/{id} | Get repo details |
| GET | /api/v1/repositories/{id}/status | Check indexing progress |
| GET | /api/v1/repositories/{id}/files | List indexed files |
| GET | /api/v1/repositories/{id}/symbols | Search symbols |
| POST | /api/v1/query | Ask a question |
| GET | /api/v1/sources/{chunk_id} | Get source code chunk |
| GET | /api/v1/symbols/{id}/dependencies | What this symbol depends on |
| GET | /api/v1/symbols/{id}/dependents | What depends on this symbol |
| GET | /health | Health check |
| GET | /metrics | Prometheus metrics |
| GET | /docs | Swagger UI |

## Configuration (.env)

### Switching LLM Models
```bash
# Use a different Ollama model
OLLAMA_MODEL=llama3.2

# or
OLLAMA_MODEL=deepseek-coder
```

### Private GitHub Repositories
```bash
# Generate at: github.com → Settings → Developer Settings → Personal Access Tokens
GITHUB_TOKEN=ghp_your_token_here
```

### Using a Faster/Better Embedding Model
```bash
EMBEDDING_MODEL=BAAI/bge-base-en-v1.5  # larger, better quality
EMBEDDING_MODEL=all-MiniLM-L6-v2       # smaller, faster
```

### Limits
```bash
MAX_REPO_SIZE_MB=500    # Reject repos larger than this
MAX_FILE_SIZE_KB=500    # Skip individual files larger than this
```

## Observability

### Grafana Dashboard
- URL: http://localhost:3001 (after running `docker compose -f docker-compose.monitoring.yml up`)
- Default login: admin / admin
- Shows: request rate, latency, indexing jobs, cache hits, errors

### Prometheus Metrics
- URL: http://localhost:9090
- Key metrics: `codelens_request_latency_seconds`, `codelens_llm_latency_seconds`

### Logs
```bash
docker compose logs -f api      # API logs
docker compose logs -f worker   # Worker logs
```

## Running Without Docker (Development)

```bash
# 1. Start dependencies
docker compose up postgres redis -d

# 2. Install Python deps
cd backend
pip install -e .[dev]

# 3. Run migrations
alembic upgrade head

# 4. Start API
uvicorn app.main:app --reload --port 8000

# 5. Start worker (separate terminal)
python -m app.workers.indexing_worker

# 6. Start frontend (separate terminal)
cd ../frontend
npm run dev
```

## Running Tests

```bash
cd backend

# Unit tests
pytest tests/unit/ -v

# With coverage
pytest tests/unit/ --cov=app --cov-report=html
open htmlcov/index.html
```

## Troubleshooting

### "Ollama not reachable"
```bash
# Make sure Ollama is running
ollama serve
# Pull the model if not downloaded
ollama pull codellama
```

### Indexing Fails
```bash
# Check worker logs
docker compose logs worker

# Check job status via API
curl http://localhost:8000/api/v1/repositories/1/status
```

### Frontend Can't Connect to API
```bash
# Make sure the API is running
curl http://localhost:8000/health
# Should return: {"status": "ok"}
```

### Database Connection Error
```bash
# Make sure postgres is healthy
docker compose ps postgres
# Should show: healthy
```

### Re-index a Repository
Just POST /api/v1/repositories/index again with the same URL — it will re-queue the job.

## GitHub Token — Do I Need One?

**For public repositories:** No token needed.

**You need a token for:**
- Private repositories
- Higher rate limits (GitHub allows 60 unauthenticated API requests/hour)

**How to get one:**
1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Select only `repo` scope (read-only is fine)
4. Copy the token and add to `.env`: `GITHUB_TOKEN=ghp_...`

## Supported Languages

| Language | Parses | Extracts |
|----------|--------|----------|
| Python (.py) | ✅ | Classes, functions, methods, imports, calls, decorators, docstrings |
| JavaScript (.js, .jsx) | ✅ | Functions, classes, methods, imports, exports, calls |
| TypeScript (.ts, .tsx) | ✅ | All JS + interfaces, enums, type aliases |
| Other | ⚠️ | Files stored but not parsed (no symbols/embeddings) |

## Limitations

- Very large repos (>500MB) are rejected by default (configurable)
- Dynamic code patterns (e.g., `getattr(obj, method_name)()`) not tracked in dependency graph
- LLM quality depends on the Ollama model — `codellama` is good for code, `llama3.2` for explanations
- First indexing of a repo can take several minutes (embedding generation is CPU-bound)
- Re-indexing is full re-index (incremental indexing planned)
