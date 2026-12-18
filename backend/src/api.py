"""FastAPI backend for the BrightCart support assistant.

Production: one server serves the API under /api and the built React app at /.
Run: uvicorn src.api:app --host 0.0.0.0 --port 8000
"""
import csv
import io
import logging
import mimetypes
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from src import auth, classifier, llm, mailer, rag, store, vector_store
from src.config import (
    CATEGORIES,
    CORS_ORIGINS,
    DOCS_DIR,
    FRONTEND_DIST,
    PRIORITIES,
    TOKEN_EXPIRE_MINUTES,
)
from src.ratelimit import login_limiter, public_limiter

# Some Windows machines map .js to text/plain in the registry, which breaks module scripts.
# Set the types the built React app needs.
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("application/json", ".json")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("brightcart.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    auth.bootstrap_admin()
    if store.count_orders() == 0:
        loaded = store.load_orders_csv()
        if loaded:
            logger.info("Loaded %s orders from the orders CSV", loaded)
    stuck = store.reset_processing_tickets()
    if stuck:
        logger.warning("Returned %s interrupted tickets to the human queue", stuck)
    if not classifier.MODEL_PATH.is_file():
        logger.warning("Classifier model not found. Run: python scripts/setup.py")
    try:
        vector_store.collection_count()
    except Exception:
        logger.warning("Policy search index not found. Upload documents or run: python -m src.vector_store")
    yield


app = FastAPI(
    title="BrightCart Support Assistant",
    version="2.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

api = APIRouter(prefix="/api")


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)


class TicketIn(BaseModel):
    subject: str = Field(min_length=2, max_length=200)
    body: str = Field(min_length=2, max_length=4000)
    customer_name: str | None = Field(default=None, max_length=100)
    customer_email: str | None = Field(default=None, max_length=200)
    order_id: str | None = Field(default=None, max_length=40)
    channel: str = Field(default="web", pattern="^(web|email|phone|chat)$")


class PublicTicketIn(BaseModel):
    subject: str = Field(min_length=2, max_length=200)
    body: str = Field(min_length=2, max_length=4000)
    customer_name: str | None = Field(default=None, max_length=100)
    customer_email: str = Field(min_length=3, max_length=200)
    order_id: str | None = Field(default=None, max_length=40)
    # Hidden field. Real people leave it empty. Bots fill it in.
    website: str = Field(default="", max_length=200)


class ApproveIn(BaseModel):
    edited_reply: str | None = Field(default=None, max_length=4000)


class CorrectIn(BaseModel):
    category: str | None = None
    priority: str | None = None


class AssignIn(BaseModel):
    email: str | None = Field(default=None, max_length=200)
    unassign: bool = False


class AskIn(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


class UserIn(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(default="agent", pattern="^(admin|agent)$")


class UserUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    role: str | None = Field(default=None, pattern="^(admin|agent)$")
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


# ---------------------------------------------------------------------------
# Security headers and error handling
# ---------------------------------------------------------------------------

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    return response


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


# ---------------------------------------------------------------------------
# Health and login
# ---------------------------------------------------------------------------

@api.get("/health")
def health():
    llm_ok = llm.is_available()
    classifier_ok = classifier.MODEL_PATH.is_file()
    try:
        index_ok = vector_store.collection_count() > 0
    except Exception:
        index_ok = False
    return {
        "status": "ok",
        "llm": llm.active_provider(),
        "llm_available": llm_ok,
        "classifier_ready": classifier_ok,
        "index_ready": index_ok,
        "orders": store.count_orders(),
        "ready": classifier_ok and index_ok,
    }


@api.post("/auth/login")
def login(payload: LoginIn, request: Request):
    client_ip = request.client.host if request.client else "unknown"
    limit_key = f"{payload.email.strip().lower()}|{client_ip}"
    if not login_limiter.allow(limit_key):
        raise HTTPException(
            status_code=429, detail="Too many login attempts. Wait a few minutes and try again."
        )
    user = auth.authenticate(payload.email, payload.password)
    if not user:
        logger.info("Failed login for %s from %s", payload.email, client_ip)
        raise HTTPException(status_code=401, detail="Wrong email or password.")
    login_limiter.reset(limit_key)
    return {
        "access_token": auth.create_token(user),
        "token_type": "bearer",
        "expires_in": TOKEN_EXPIRE_MINUTES * 60,
        "user": user,
    }


@api.get("/auth/me")
def me(user: dict = Depends(auth.get_current_user)):
    return user


# ---------------------------------------------------------------------------
# Public customer form (no login)
# ---------------------------------------------------------------------------

def _process_ticket(ticket_id: int) -> None:
    """Write the AI reply for a ticket in the background, then route it."""
    ticket = store.get_ticket(ticket_id)
    if not ticket or ticket["status"] != "processing":
        return
    order = ticket["order"] if ticket.get("order_verified") else None
    try:
        result = rag.answer_ticket(ticket["subject"], ticket["body"], order=order)
    except Exception:
        logger.exception("AI processing failed for ticket %s", ticket_id)
        store.update_ticket(
            ticket_id,
            status="needs_human",
            escalation_reasons=["AI processing failed; click Regenerate AI draft"],
        )
        return
    fields = {
        "reply": result["reply"],
        "sources": result["sources"],
        "escalation_reasons": result["escalation_reasons"],
        "top_similarity": result["top_similarity"],
        "status": result["status"],
    }
    if not ticket.get("corrected_category"):
        fields["category"] = result["category"]
        fields["category_confidence"] = result["category_confidence"]
    if not ticket.get("predicted_category"):
        fields["predicted_category"] = result["category"]
    if not ticket.get("corrected_priority"):
        fields["priority"] = result["priority"]
        fields["priority_confidence"] = result["priority_confidence"]
    if not ticket.get("predicted_priority"):
        fields["predicted_priority"] = result["priority"]
    updated = store.update_ticket(ticket_id, **fields)
    if updated:
        store.add_audit("ai-worker", "ticket.processed", ticket_id, f"status={result['status']}")


@api.post("/public/tickets")
def submit_public_ticket(payload: PublicTicketIn, request: Request, background_tasks: BackgroundTasks):
    """Customer sends a query from the public form. No account is needed.

    Flow:
    1. Check the order number + email pair against the order list.
    2. If an order number was given but not verified, hold the ticket for a
       human agent. No AI draft, so no wrong order facts reach the customer.
    3. Otherwise the ticket is saved as `processing` and the form answers at
       once. The AI writes the reply in the background (with verified order
       facts) and sets the ticket to `auto_replied` or `needs_human`.
    4. The reply is a draft only. A human agent must approve it.
    """
    client_ip = request.client.host if request.client else "unknown"
    if not public_limiter.allow(client_ip):
        raise HTTPException(
            status_code=429, detail="Too many tickets from this address. Wait a few minutes and try again."
        )
    if payload.website.strip():
        # Honeypot hit: pretend success and drop the ticket.
        return {"id": None, "status": "received", "order_verified": False}
    try:
        email = auth.validate_email(payload.customer_email)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    check = store.check_order(payload.order_id, email)
    pred = classifier.predict(payload.subject, payload.body)
    unverified_order = bool(check["order_id"]) and not check["verified"]
    result = {
        "category": pred["category"],
        "category_confidence": pred["category_confidence"],
        "priority": pred["priority"],
        "priority_confidence": pred["priority_confidence"],
        "reply": None,
        "status": "needs_human" if unverified_order else "processing",
        "sources": [],
        "escalation_reasons": ["order not verified"] if unverified_order else [],
        "top_similarity": None,
    }
    saved = store.create_ticket(
        payload.subject,
        payload.body,
        result,
        customer_name=(payload.customer_name or "").strip() or None,
        customer_email=email,
        channel="web",
        order_id=check["order_id"],
        order_verified=check["verified"],
        order=check["order"],
    )
    if saved["status"] == "processing":
        background_tasks.add_task(_process_ticket, saved["id"])
    store.add_audit(
        "public-form",
        "ticket.submitted",
        saved["id"],
        f"order_verified={check['verified']} status={saved['status']}",
    )
    return {
        "id": saved["id"],
        "status": "received",
        "order_verified": bool(check["verified"]),
        "ticket_status": saved["status"],
    }


# ---------------------------------------------------------------------------
# Users (admin only)
# ---------------------------------------------------------------------------

@api.get("/users")
def list_users(_admin: dict = Depends(auth.require_admin)):
    return store.list_users()


@api.post("/users")
def create_user(payload: UserIn, _admin: dict = Depends(auth.require_admin)):
    try:
        email = auth.validate_email(payload.email)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if store.get_user_with_hash(email):
        raise HTTPException(status_code=409, detail="A user with this email already exists.")
    return store.create_user(
        email, payload.name, auth.hash_password(payload.password), role=payload.role
    )


@api.patch("/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdateIn,
    admin: dict = Depends(auth.require_admin),
):
    target = store.get_user(user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    fields = payload.model_dump(exclude_unset=True, exclude_none=True)
    if user_id == admin["id"]:
        if fields.get("is_active") is False:
            raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
        if fields.get("role") == "agent":
            raise HTTPException(status_code=400, detail="You cannot remove your own admin role.")
    if "password" in fields:
        fields["password_hash"] = auth.hash_password(fields.pop("password"))
    return store.update_user(user_id, **fields)


# ---------------------------------------------------------------------------
# Tickets
# ---------------------------------------------------------------------------

@api.post("/tickets")
def create_ticket(ticket: TicketIn, user: dict = Depends(auth.get_current_user)):
    """New ticket: classify with ML, answer with RAG, route by confidence."""
    customer_email = None
    if ticket.customer_email and ticket.customer_email.strip():
        try:
            customer_email = auth.validate_email(ticket.customer_email)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    customer_name = (ticket.customer_name or "").strip() or None
    check = store.check_order(ticket.order_id, customer_email)
    order = check["order"] if check["verified"] else None
    result = rag.answer_ticket(ticket.subject, ticket.body, order=order)
    if check["order_id"] and not check["verified"]:
        result["status"] = "needs_human"
        result["escalation_reasons"] = list(result.get("escalation_reasons") or []) + ["order not verified"]
    saved = store.create_ticket(
        ticket.subject,
        ticket.body,
        result,
        customer_name=customer_name,
        customer_email=customer_email,
        channel=ticket.channel,
        order_id=check["order_id"],
        order_verified=check["verified"],
        order=check["order"],
    )
    store.add_audit(user["email"], "ticket.created", saved["id"], f"status={saved['status']}")
    saved["llm"] = result["llm"]
    saved["escalation_reasons"] = result["escalation_reasons"]
    return saved


@api.get("/tickets/export.csv")
def export_tickets(_user: dict = Depends(auth.get_current_user)):
    """Download all tickets as a CSV file."""
    columns = [
        "id", "created_at", "status", "category", "priority",
        "predicted_category", "predicted_priority", "corrected_category", "corrected_priority",
        "customer_name", "customer_email", "channel", "assigned_to",
        "order_id", "order_verified", "escalated_to_admin",
        "subject", "body", "reply", "edited_reply", "reviewed_by", "reviewed_at", "reply_sent_at",
    ]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for ticket in store.list_tickets():
        writer.writerow({c: ticket.get(c) for c in columns})
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="tickets.csv"'},
    )


@api.get("/tickets")
def list_tickets(
    status: str | None = None,
    q: str | None = Query(default=None, max_length=200),
    category: str | None = None,
    assigned_to: str | None = Query(default=None, max_length=200),
    escalated: bool | None = None,
    limit: int = Query(default=store.DEFAULT_PAGE_SIZE, ge=1, le=store.MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
    _user: dict = Depends(auth.get_current_user),
):
    items = store.list_tickets(
        status=status, q=q, category=category, assigned_to=assigned_to, escalated=escalated,
        limit=limit, offset=offset,
    )
    total = store.count_tickets(
        status=status, q=q, category=category, assigned_to=assigned_to, escalated=escalated
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@api.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int, _user: dict = Depends(auth.get_current_user)):
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@api.post("/tickets/{ticket_id}/draft")
def draft_ticket(ticket_id: int, user: dict = Depends(auth.get_current_user)):
    """Write a new AI reply draft, or regenerate one (for example after the LLM was down)."""
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket["status"] == "approved":
        raise HTTPException(status_code=409, detail="Ticket is already approved.")
    order = ticket["order"] if ticket.get("order_verified") else None
    result = rag.answer_ticket(ticket["subject"], ticket["body"], order=order)
    fields = {
        "reply": result["reply"],
        "sources": result["sources"],
        "escalation_reasons": result["escalation_reasons"],
        "top_similarity": result["top_similarity"],
    }
    if not ticket.get("corrected_category"):
        fields["category"] = result["category"]
        fields["category_confidence"] = result["category_confidence"]
    if not ticket.get("predicted_category"):
        fields["predicted_category"] = result["category"]
    if not ticket.get("corrected_priority"):
        fields["priority"] = result["priority"]
        fields["priority_confidence"] = result["priority_confidence"]
    if not ticket.get("predicted_priority"):
        fields["predicted_priority"] = result["priority"]
    updated = store.update_ticket(ticket_id, **fields)
    store.add_audit(user["email"], "ticket.drafted", ticket_id, f"llm={result.get('llm', '')}")
    return updated


@api.post("/tickets/{ticket_id}/approve")
def approve_ticket(
    ticket_id: int,
    payload: ApproveIn | None = None,
    user: dict = Depends(auth.get_current_user),
):
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    fields = {
        "status": "approved",
        "escalated_to_admin": False,
        "reviewed_by": user["email"],
        "reviewed_at": store._now(),
    }
    if payload and payload.edited_reply and payload.edited_reply.strip():
        fields["edited_reply"] = payload.edited_reply.strip()
    updated = store.update_ticket(ticket_id, **fields)
    email_sent = False
    email_error = None
    final_reply = (updated.get("edited_reply") or updated.get("reply") or "").strip()
    if updated.get("customer_email") and final_reply:
        if mailer.is_configured():
            try:
                mailer.send_reply(updated["customer_email"], updated["subject"], final_reply)
                email_sent = True
                updated = store.update_ticket(ticket_id, reply_sent_at=store._now())
            except mailer.MailError as exc:
                email_error = str(exc)
                logger.warning("Reply email failed for ticket %s: %s", ticket_id, exc)
        else:
            email_error = "SMTP is not configured; the email was not sent."
    store.add_audit(user["email"], "ticket.approved", ticket_id, f"email_sent={email_sent}")
    updated["email_sent"] = email_sent
    if email_error:
        updated["email_error"] = email_error
    return updated


@api.post("/tickets/{ticket_id}/escalate")
def escalate_ticket(ticket_id: int, user: dict = Depends(auth.get_current_user)):
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    updated = store.update_ticket(
        ticket_id,
        status="needs_human",
        escalated_to_admin=False,
        reviewed_by=user["email"],
        reviewed_at=store._now(),
    )
    store.add_audit(user["email"], "ticket.escalated", ticket_id)
    return updated


@api.post("/tickets/{ticket_id}/escalate-admin")
def escalate_to_admin(ticket_id: int, user: dict = Depends(auth.get_current_user)):
    """Send a ticket to the admin queue. The agent handles normal cases alone."""
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket["status"] in ("approved", "closed"):
        raise HTTPException(status_code=409, detail="Ticket is already resolved.")
    updated = store.update_ticket(
        ticket_id,
        status="needs_human",
        escalated_to_admin=True,
        reviewed_by=user["email"],
        reviewed_at=store._now(),
    )
    store.add_audit(user["email"], "ticket.escalated_admin", ticket_id)
    return updated


@api.post("/tickets/{ticket_id}/clear-escalation")
def clear_admin_escalation(ticket_id: int, user: dict = Depends(auth.require_admin)):
    """Admin marks an escalated ticket as taken care of."""
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    updated = store.update_ticket(ticket_id, escalated_to_admin=False)
    store.add_audit(user["email"], "ticket.escalation_cleared", ticket_id)
    return updated


@api.post("/tickets/{ticket_id}/correct")
def correct_ticket(
    ticket_id: int,
    payload: CorrectIn,
    user: dict = Depends(auth.get_current_user),
):
    """Save a human correction of the predicted category and/or priority."""
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    fields: dict = {}
    changes = []
    if payload.category is not None:
        if payload.category not in CATEGORIES:
            raise HTTPException(status_code=422, detail=f"Category must be one of: {', '.join(CATEGORIES)}")
        fields["category"] = payload.category
        fields["corrected_category"] = payload.category
        changes.append(f"category={payload.category}")
    if payload.priority is not None:
        if payload.priority not in PRIORITIES:
            raise HTTPException(status_code=422, detail=f"Priority must be one of: {', '.join(PRIORITIES)}")
        fields["priority"] = payload.priority
        fields["corrected_priority"] = payload.priority
        changes.append(f"priority={payload.priority}")
    if not fields:
        raise HTTPException(status_code=422, detail="Send a category or a priority to correct.")
    updated = store.update_ticket(ticket_id, **fields)
    store.add_audit(user["email"], "ticket.corrected", ticket_id, ", ".join(changes))
    return updated


@api.post("/tickets/{ticket_id}/assign")
def assign_ticket(
    ticket_id: int,
    payload: AssignIn | None = None,
    user: dict = Depends(auth.get_current_user),
):
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    payload = payload or AssignIn()
    if payload.unassign:
        assigned_to = None
        detail = "unassigned"
    elif payload.email:
        target = store.get_user_with_hash(payload.email)
        if not target or not target.get("is_active"):
            raise HTTPException(status_code=404, detail="Active user not found")
        assigned_to = target["email"]
        detail = assigned_to
    else:
        assigned_to = user["email"]
        detail = assigned_to
    updated = store.update_ticket(ticket_id, assigned_to=assigned_to)
    store.add_audit(user["email"], "ticket.assigned", ticket_id, detail)
    return updated


@api.post("/tickets/{ticket_id}/close")
def close_ticket(ticket_id: int, user: dict = Depends(auth.get_current_user)):
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    updated = store.update_ticket(
        ticket_id,
        status="closed",
        escalated_to_admin=False,
        reviewed_by=user["email"],
        reviewed_at=store._now(),
    )
    store.add_audit(user["email"], "ticket.closed", ticket_id)
    return updated


@api.get("/audit")
def audit_log(
    limit: int = Query(default=50, ge=1, le=200),
    ticket_id: int | None = None,
    _admin: dict = Depends(auth.require_admin),
):
    return store.list_audit(limit=limit, ticket_id=ticket_id)


@api.post("/ask")
def ask(payload: AskIn, _user: dict = Depends(auth.get_current_user)):
    """Ask a policy question directly (RAG question answering)."""
    try:
        return rag.ask_docs(payload.question)
    except llm.LLMError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Admin data: order records and policy documents
# ---------------------------------------------------------------------------

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
DOC_SUFFIXES = {".md", ".pdf"}


def _doc_list() -> list[dict]:
    items = []
    if DOCS_DIR.is_dir():
        for path in sorted(DOCS_DIR.iterdir()):
            if path.is_file() and path.suffix.lower() in DOC_SUFFIXES:
                stat = path.stat()
                items.append({
                    "name": path.name,
                    "size": stat.st_size,
                    "type": path.suffix.lower().lstrip("."),
                    "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(
                        timespec="seconds"
                    ),
                })
    return items


def _indexed_chunks() -> int | None:
    try:
        return vector_store.collection_count()
    except Exception:
        return None


@api.get("/admin/orders")
def admin_list_orders(_admin: dict = Depends(auth.require_admin)):
    items = store.list_orders()
    return {"items": items, "total": len(items)}


@api.delete("/admin/orders/{order_id}")
def admin_delete_order(order_id: str, admin: dict = Depends(auth.require_admin)):
    if not store.delete_order(order_id):
        raise HTTPException(status_code=404, detail="Order not found")
    store.add_audit(admin["email"], "order.deleted", None, order_id.strip().upper())
    return {"deleted": order_id.strip().upper(), "total": store.count_orders()}


@api.post("/admin/orders/upload")
async def admin_upload_orders(
    file: UploadFile = File(...),
    mode: str = Form("replace"),
    admin: dict = Depends(auth.require_admin),
):
    """Upload a CSV order list. mode=replace swaps the list; mode=merge adds and updates."""
    if mode not in ("replace", "merge"):
        raise HTTPException(status_code=422, detail="mode must be 'replace' or 'merge'.")
    filename = Path(file.filename or "").name
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=422, detail="Upload a CSV file (.csv).")
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=422, detail="The file is too large (max 5 MB).")
    try:
        text_data = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=422, detail="The CSV must be UTF-8 text.") from exc
    reader = csv.DictReader(io.StringIO(text_data))
    columns = {(name or "").strip().lower() for name in (reader.fieldnames or [])}
    missing = [name for name in ("order_id", "customer_email") if name not in columns]
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"The CSV needs these columns: {', '.join(missing)}. Expected: order_id, customer_email, customer_name, status, items, total, placed_at, shipped_at, delivered_at.",
        )
    rows = []
    for line_no, row in enumerate(reader, start=2):
        clean = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        if not clean.get("order_id"):
            continue
        email = clean.get("customer_email", "")
        local, _, domain = email.partition("@")
        if not local or "." not in domain:
            raise HTTPException(
                status_code=422, detail=f"Row {line_no}: customer_email is not a valid email address."
            )
        rows.append(clean)
    if not rows:
        raise HTTPException(status_code=422, detail="The CSV has no order rows.")
    saved = store.import_orders(rows, replace=(mode == "replace"))
    store.add_audit(admin["email"], "orders.uploaded", None, f"file={filename} count={saved} mode={mode}")
    return {"imported": saved, "total": store.count_orders(), "filename": filename, "mode": mode}


@api.get("/admin/docs")
def admin_list_docs(_admin: dict = Depends(auth.require_admin)):
    items = _doc_list()
    counts = vector_store.chunk_counts()
    for item in items:
        item["chunks"] = counts.get(item["name"], 0)
    return {"items": items, "total": len(items), "indexed_chunks": _indexed_chunks()}


def _rebuild_or_clear_index() -> int:
    """Rebuild the index from DOCS_DIR. Clear it when no documents remain."""
    remaining = _doc_list()
    if not remaining:
        vector_store.clear_index()
        return 0
    return vector_store.build_index()


@api.post("/admin/docs/reindex")
async def admin_reindex_docs(admin: dict = Depends(auth.require_admin)):
    """Rebuild the search index from the saved documents in the policy folder."""
    try:
        chunks = await run_in_threadpool(_rebuild_or_clear_index)
    except Exception as exc:
        logger.exception("Policy index rebuild failed")
        raise HTTPException(
            status_code=500, detail="The search index rebuild failed. Check the document content and try again."
        ) from exc
    store.add_audit(admin["email"], "docs.reindexed", None, f"chunks={chunks}")
    return {"chunks": chunks, "indexed_chunks": chunks, "total": len(_doc_list())}


@api.delete("/admin/docs/{name}")
async def admin_delete_doc(name: str, admin: dict = Depends(auth.require_admin)):
    """Delete one policy document and rebuild the search index."""
    if Path(name).name != name or Path(name).suffix.lower() not in DOC_SUFFIXES:
        raise HTTPException(status_code=422, detail="File name is not valid.")
    path = DOCS_DIR / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Document not found")
    path.unlink()
    try:
        chunks = await run_in_threadpool(_rebuild_or_clear_index)
    except Exception as exc:
        logger.exception("Policy index rebuild failed after delete")
        raise HTTPException(
            status_code=500, detail="File was deleted, but the search index rebuild failed. Try Rebuild index."
        ) from exc
    store.add_audit(admin["email"], "docs.deleted", None, f"file={name} chunks={chunks}")
    return {"deleted": name, "chunks": chunks, "indexed_chunks": chunks, "total": len(_doc_list())}


@api.post("/admin/docs/upload")
async def admin_upload_docs(
    files: list[UploadFile] = File(...),
    admin: dict = Depends(auth.require_admin),
):
    """Upload .md or .pdf policy documents, save them, and rebuild the search index."""
    if not files:
        raise HTTPException(status_code=422, detail="Choose at least one .md or .pdf file.")
    checked: list[tuple[str, bytes]] = []
    for file in files:
        original = Path(file.filename or "").name
        suffix = Path(original).suffix.lower()
        if suffix not in DOC_SUFFIXES:
            raise HTTPException(
                status_code=422,
                detail=f"{original or 'File'}: only .md and .pdf files are allowed.",
            )
        raw = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(raw) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=422, detail=f"{original}: the file is too large (max 5 MB).")
        if not raw.strip():
            raise HTTPException(status_code=422, detail=f"{original}: the file is empty.")
        clean_name = re.sub(r"[^A-Za-z0-9._()\[\] -]", "_", original).strip(" .")
        if not clean_name or clean_name.startswith(".") or Path(clean_name).suffix.lower() != suffix:
            raise HTTPException(status_code=422, detail=f"{original}: the file name is not valid.")
        checked.append((clean_name, raw))

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    saved_names = []
    for clean_name, raw in checked:
        (DOCS_DIR / clean_name).write_bytes(raw)
        saved_names.append(clean_name)
    try:
        chunks = await run_in_threadpool(vector_store.build_index)
    except Exception as exc:
        logger.exception("Policy index rebuild failed")
        raise HTTPException(
            status_code=500,
            detail="Files were saved, but the search index rebuild failed. Check the file content and try again.",
        ) from exc
    store.add_audit(
        admin["email"], "docs.uploaded", None, f"files={','.join(saved_names)} chunks={chunks}"
    )
    return {"uploaded": saved_names, "chunks": chunks, "indexed_chunks": chunks}


@api.get("/stats")
def stats(_user: dict = Depends(auth.get_current_user)):
    return store.stats()


@api.get("/analytics")
def analytics(_user: dict = Depends(auth.get_current_user)):
    """Ticket analytics for the dashboard."""
    return store.analytics()


app.include_router(api)


# ---------------------------------------------------------------------------
# Built React app (single server in production)
# ---------------------------------------------------------------------------

_ASSETS_DIR = FRONTEND_DIST / "assets"
if _ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=_ASSETS_DIR), name="assets")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str):
    if full_path.startswith("api/") or full_path == "api":
        raise HTTPException(status_code=404, detail="Not found")
    dist = FRONTEND_DIST.resolve()
    if full_path:
        candidate = (dist / full_path).resolve()
        if candidate.is_file() and candidate.is_relative_to(dist):
            return FileResponse(candidate)
    index = dist / "index.html"
    if index.is_file():
        return FileResponse(index)
    return JSONResponse(
        status_code=503,
        content={"detail": "Frontend build not found. Run 'npm run build' in frontend/."},
    )
