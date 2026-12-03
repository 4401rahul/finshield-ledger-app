from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

app = FastAPI(
    title="FinShield Ledger API",
    description="Expense & payment tracking microservice for DevSecOps portfolio demo",
    version="0.1.0",
)

REQUEST_COUNT = Counter(
    "finshield_http_requests_total",
    "Total HTTP requests by method, endpoint, and status",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "finshield_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["endpoint"],
)
LEDGER_VOLUME = Counter(
    "finshield_ledger_amount_total",
    "Cumulative transaction amount by type",
    ["entry_type"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


class LedgerEntryCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=100)
    amount: float = Field(..., gt=0, le=1_000_000)
    entry_type: Literal["expense", "payment"]
    category: str = Field(default="general", min_length=2, max_length=40)


class LedgerEntry(LedgerEntryCreate):
    id: str
    created_at: str


ENTRIES: list[LedgerEntry] = [
    LedgerEntry(
        id="txn-seed-001",
        title="Cloud Lab Hosting",
        amount=45.00,
        entry_type="expense",
        category="infrastructure",
        created_at=datetime.now(timezone.utc).isoformat(),
    ),
    LedgerEntry(
        id="txn-seed-002",
        title="Client Retainer Settlement",
        amount=500.00,
        entry_type="payment",
        category="income",
        created_at=datetime.now(timezone.utc).isoformat(),
    ),
]


@app.get("/")
def root() -> dict[str, str]:
    REQUEST_COUNT.labels(method="GET", endpoint="/", status="200").inc()
    return {"service": "finshield-ledger", "status": "running", "docs": "/docs"}


@app.get("/health")
def health() -> dict[str, str]:
    REQUEST_COUNT.labels(method="GET", endpoint="/health", status="200").inc()
    return {"status": "ok", "service": "finshield-ledger"}


@app.get("/metrics")
def metrics() -> PlainTextResponse:
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/v1/entries", response_model=list[LedgerEntry])
def list_entries() -> list[LedgerEntry]:
    with REQUEST_LATENCY.labels(endpoint="/api/v1/entries").time():
        REQUEST_COUNT.labels(method="GET", endpoint="/api/v1/entries", status="200").inc()
        return ENTRIES


@app.post("/api/v1/entries", response_model=LedgerEntry, status_code=201)
def create_entry(payload: LedgerEntryCreate) -> LedgerEntry:
    with REQUEST_LATENCY.labels(endpoint="/api/v1/entries").time():
        entry = LedgerEntry(
            id=f"txn-{uuid4().hex[:8]}",
            title=payload.title,
            amount=round(payload.amount, 2),
            entry_type=payload.entry_type,
            category=payload.category,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        ENTRIES.append(entry)
        LEDGER_VOLUME.labels(entry_type=payload.entry_type).inc(entry.amount)
        REQUEST_COUNT.labels(method="POST", endpoint="/api/v1/entries", status="201").inc()
        return entry


@app.get("/api/v1/entries/{entry_id}", response_model=LedgerEntry)
def get_entry(entry_id: str) -> LedgerEntry:
    for item in ENTRIES:
        if item.id == entry_id:
            REQUEST_COUNT.labels(method="GET", endpoint="/api/v1/entries/{id}", status="200").inc()
            return item
    REQUEST_COUNT.labels(method="GET", endpoint="/api/v1/entries/{id}", status="404").inc()
    raise HTTPException(status_code=404, detail="Ledger entry not found")


@app.get("/api/v1/summary")
def get_summary() -> dict[str, float | int]:
    payments = round(sum(e.amount for e in ENTRIES if e.entry_type == "payment"), 2)
    expenses = round(sum(e.amount for e in ENTRIES if e.entry_type == "expense"), 2)
    REQUEST_COUNT.labels(method="GET", endpoint="/api/v1/summary", status="200").inc()
    return {
        "total_payments": payments,
        "total_expenses": expenses,
        "net_balance": round(payments - expenses, 2),
        "transaction_count": len(ENTRIES),
    }
