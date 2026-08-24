import time
import uuid
from contextlib import asynccontextmanager
from typing import Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app, Counter, Histogram

from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.session import init_db
from app.api.v1 import repositories, query, sources, symbols

settings = get_settings()
logger = get_logger(__name__)

# Prometheus metrics
REQUESTS_TOTAL = Counter('codelens_requests_total', 'Total requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('codelens_request_latency_seconds', 'Request latency in seconds')
RETRIEVAL_LATENCY = Histogram('codelens_retrieval_latency_seconds', 'Retrieval latency in seconds')
LLM_LATENCY = Histogram('codelens_llm_latency_seconds', 'LLM latency in seconds')
INDEXING_JOBS_TOTAL = Counter('codelens_indexing_jobs_total', 'Total indexing jobs', ['status'])
CACHE_HITS = Counter('codelens_cache_hits_total', 'Cache hits')
CACHE_MISSES = Counter('codelens_cache_misses_total', 'Cache misses')
ERRORS_TOTAL = Counter('codelens_errors_total', 'Total errors', ['type'])

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("CodeLens API starting up")
    await init_db()
    yield
    logger.info("CodeLens API shutting down")

app = FastAPI(
    title="CodeLens API",
    description="AI Software Engineering Assistant - RAG over GitHub repos",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request ID + latency middleware
@app.middleware("http")
async def request_middleware(request: Request, call_next: Callable) -> Response:
    request_id = str(uuid.uuid4())[:8]
    request.state.request_id = request_id
    start = time.time()
    response = await call_next(request)
    latency = time.time() - start
    REQUEST_LATENCY.observe(latency)
    REQUESTS_TOTAL.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code,
    ).inc()
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time"] = f"{latency:.3f}s"
    return response

# Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# API routers
app.include_router(repositories.router, prefix="/api/v1")
app.include_router(query.router, prefix="/api/v1")
app.include_router(sources.router, prefix="/api/v1")
app.include_router(symbols.router, prefix="/api/v1")

@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok", "version": "0.1.0"}

@app.get("/ready", tags=["health"])
async def readiness_check():
    # TODO: check DB + Redis connectivity
    return {"status": "ready", "database": "ok", "redis": "ok"}
