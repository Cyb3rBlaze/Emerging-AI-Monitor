import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import health, source_groups, sources, documents, findings, agents, raw_items, daily_reports
from app.workers.metrics_cron import metrics_cron_loop
from app.services.report_pdf_service import ensure_reports_dir

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(metrics_cron_loop())
    yield
    task.cancel()


app = FastAPI(title="Emerging AI Monitor", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = "/api/v1"
app.include_router(health.router, prefix=prefix)
app.include_router(source_groups.router, prefix=prefix)
app.include_router(sources.router, prefix=prefix)
app.include_router(documents.router, prefix=prefix)
app.include_router(findings.router, prefix=prefix)
app.include_router(agents.router, prefix=prefix)
app.include_router(raw_items.router, prefix=prefix)
app.include_router(daily_reports.router, prefix=prefix)
app.mount("/report-files", StaticFiles(directory=str(ensure_reports_dir())), name="report-files")
