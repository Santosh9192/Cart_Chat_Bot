"""SQLAlchemy store for tickets, orders, and users on SQLite."""
import csv
import json
import re
import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import Boolean, Float, Integer, Text, create_engine, delete, func, or_, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from src.config import DB_PATH

_TICKET_UPDATABLE_FIELDS = {
    "edited_reply",
    "status",
    "reply",
    "category",
    "category_confidence",
    "priority",
    "priority_confidence",
    "sources",
    "escalation_reasons",
    "top_similarity",
    "reviewed_by",
    "reviewed_at",
    "customer_name",
    "customer_email",
    "channel",
    "assigned_to",
    "predicted_category",
    "predicted_priority",
    "corrected_category",
    "corrected_priority",
    "reply_sent_at",
    "order_id",
    "order_verified",
    "order_snapshot",
    "escalated_to_admin",
}

_USER_UPDATABLE_FIELDS = {"name", "role", "is_active", "password_hash"}

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200


class Base(DeclarativeBase):
    pass


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(Text)
    category_confidence: Mapped[float | None] = mapped_column(Float)
    priority: Mapped[str | None] = mapped_column(Text)
    priority_confidence: Mapped[float | None] = mapped_column(Float)
    reply: Mapped[str | None] = mapped_column(Text)
    edited_reply: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[str | None] = mapped_column(Text)
    escalation_reasons: Mapped[str | None] = mapped_column(Text)
    top_similarity: Mapped[float | None] = mapped_column(Float)
    reviewed_by: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[str | None] = mapped_column(Text)
    customer_name: Mapped[str | None] = mapped_column(Text)
    customer_email: Mapped[str | None] = mapped_column(Text)
    channel: Mapped[str | None] = mapped_column(Text)
    assigned_to: Mapped[str | None] = mapped_column(Text)
    predicted_category: Mapped[str | None] = mapped_column(Text)
    predicted_priority: Mapped[str | None] = mapped_column(Text)
    corrected_category: Mapped[str | None] = mapped_column(Text)
    corrected_priority: Mapped[str | None] = mapped_column(Text)
    reply_sent_at: Mapped[str | None] = mapped_column(Text)
    order_id: Mapped[str | None] = mapped_column(Text)
    order_verified: Mapped[bool | None] = mapped_column(Boolean)
    order_snapshot: Mapped[str | None] = mapped_column(Text)
    escalated_to_admin: Mapped[bool | None] = mapped_column(Boolean)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, nullable=False)


class Order(Base):
    __tablename__ = "orders"

    order_id: Mapped[str] = mapped_column(Text, primary_key=True)
    customer_email: Mapped[str] = mapped_column(Text, nullable=False)
    customer_name: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(Text)
    items: Mapped[str | None] = mapped_column(Text)
    total: Mapped[float | None] = mapped_column(Float)
    placed_at: Mapped[str | None] = mapped_column(Text)
    shipped_at: Mapped[str | None] = mapped_column(Text)
    delivered_at: Mapped[str | None] = mapped_column(Text)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_email: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    ticket_id: Mapped[int | None] = mapped_column(Integer)
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False, default="agent")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[str] = mapped_column(Text, nullable=False)


engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False, "timeout": 15},
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def _enable_sqlite_wal() -> None:
    """Use WAL so reads do not block while a ticket is being written."""
    try:
        with engine.connect() as conn:
            conn.execute(text("PRAGMA journal_mode=WAL"))
            conn.execute(text("PRAGMA busy_timeout=15000"))
            conn.commit()
    except Exception:  # pragma: no cover - non-SQLite URL or locked file
        pass


def _add_missing_columns() -> None:
    """Add new columns to an existing database (lightweight migration)."""
    wanted = {
        "tickets": {
            "reviewed_by": "TEXT",
            "reviewed_at": "TEXT",
            "customer_name": "TEXT",
            "customer_email": "TEXT",
            "channel": "TEXT",
            "assigned_to": "TEXT",
            "predicted_category": "TEXT",
            "predicted_priority": "TEXT",
            "corrected_category": "TEXT",
            "corrected_priority": "TEXT",
            "reply_sent_at": "TEXT",
            "order_id": "TEXT",
            "order_verified": "BOOLEAN",
            "order_snapshot": "TEXT",
            "escalated_to_admin": "BOOLEAN",
        },
    }
    with engine.begin() as conn:
        for table, columns in wanted.items():
            existing = {
                row[1] for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            }
            for name, kind in columns.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {kind}"))


Base.metadata.create_all(engine)
_add_missing_columns()
_enable_sqlite_wal()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Tickets
# ---------------------------------------------------------------------------

def _to_dict(ticket: Ticket) -> dict:
    data = {c.name: getattr(ticket, c.name) for c in Ticket.__table__.columns}
    for key in ("sources", "escalation_reasons"):
        raw = data.get(key)
        data[key] = json.loads(raw) if raw else []
    raw_order = data.pop("order_snapshot", None)
    data["order"] = json.loads(raw_order) if raw_order else None
    data["order_verified"] = bool(data.get("order_verified"))
    data["escalated_to_admin"] = bool(data.get("escalated_to_admin"))
    return data


def create_ticket(
    subject: str,
    body: str,
    result: dict,
    customer_name: str | None = None,
    customer_email: str | None = None,
    channel: str | None = "web",
    order_id: str | None = None,
    order_verified: bool = False,
    order: dict | None = None,
) -> dict:
    now = _now()
    ticket = Ticket(
        subject=subject,
        body=body,
        category=result.get("category"),
        category_confidence=result.get("category_confidence"),
        priority=result.get("priority"),
        priority_confidence=result.get("priority_confidence"),
        reply=result.get("reply"),
        status=result.get("status", "needs_human"),
        sources=json.dumps(result.get("sources", [])),
        escalation_reasons=json.dumps(result.get("escalation_reasons", [])),
        top_similarity=result.get("top_similarity"),
        predicted_category=result.get("category"),
        predicted_priority=result.get("priority"),
        customer_name=customer_name,
        customer_email=customer_email,
        channel=channel,
        order_id=order_id,
        order_verified=bool(order_verified),
        order_snapshot=json.dumps(order) if order else None,
        escalated_to_admin=False,
        created_at=now,
        updated_at=now,
    )
    with SessionLocal() as session:
        session.add(ticket)
        session.commit()
        session.refresh(ticket)
        return _to_dict(ticket)


def _ticket_filters(stmt, status, q, category, assigned_to=None, escalated=None):
    if status:
        stmt = stmt.where(Ticket.status == status)
    if escalated:
        stmt = stmt.where(Ticket.escalated_to_admin.is_(True))
    if category:
        stmt = stmt.where(Ticket.category == category)
    if assigned_to:
        stmt = stmt.where(Ticket.assigned_to == assigned_to)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Ticket.subject.ilike(pattern),
                Ticket.body.ilike(pattern),
                Ticket.customer_email.ilike(pattern),
            )
        )
    return stmt


def reset_processing_tickets() -> int:
    """Return tickets left in 'processing' by a stopped server to the human queue."""
    reason = "AI processing interrupted by server restart; click Regenerate AI draft"
    with SessionLocal() as session:
        rows = session.scalars(select(Ticket).where(Ticket.status == "processing")).all()
        for ticket in rows:
            ticket.status = "needs_human"
            reasons = json.loads(ticket.escalation_reasons) if ticket.escalation_reasons else []
            if reason not in reasons:
                reasons.append(reason)
            ticket.escalation_reasons = json.dumps(reasons)
            ticket.updated_at = _now()
        session.commit()
        return len(rows)


def list_tickets(
    status: str | None = None,
    q: str | None = None,
    category: str | None = None,
    assigned_to: str | None = None,
    escalated: bool | None = None,
    limit: int | None = None,
    offset: int = 0,
) -> list[dict]:
    stmt = _ticket_filters(select(Ticket), status, q, category, assigned_to, escalated).order_by(Ticket.id.desc())
    if limit is not None:
        stmt = stmt.limit(max(1, min(limit, MAX_PAGE_SIZE))).offset(max(0, offset))
    with SessionLocal() as session:
        rows = session.scalars(stmt).all()
        return [_to_dict(r) for r in rows]


def count_tickets(
    status: str | None = None,
    q: str | None = None,
    category: str | None = None,
    assigned_to: str | None = None,
    escalated: bool | None = None,
) -> int:
    stmt = _ticket_filters(select(func.count()).select_from(Ticket), status, q, category, assigned_to, escalated)
    with SessionLocal() as session:
        return session.scalar(stmt) or 0


def get_ticket(ticket_id: int) -> dict | None:
    with SessionLocal() as session:
        ticket = session.get(Ticket, ticket_id)
        return _to_dict(ticket) if ticket else None


def update_ticket(ticket_id: int, **fields) -> dict | None:
    unknown = set(fields) - _TICKET_UPDATABLE_FIELDS
    if unknown:
        raise ValueError(f"Unknown ticket fields: {sorted(unknown)}")
    with SessionLocal() as session:
        ticket = session.get(Ticket, ticket_id)
        if not ticket:
            return None
        for key, value in fields.items():
            if key in ("sources", "escalation_reasons") and not isinstance(value, str):
                value = json.dumps(value)
            setattr(ticket, key, value)
        ticket.updated_at = _now()
        session.commit()
        session.refresh(ticket)
        return _to_dict(ticket)


def stats() -> dict:
    with SessionLocal() as session:
        total = session.scalar(select(func.count()).select_from(Ticket)) or 0
        rows = session.execute(
            select(Ticket.status, func.count()).group_by(Ticket.status)
        ).all()
        by_status = {status: count for status, count in rows}
    auto = by_status.get("auto_replied", 0)
    return {
        "total": total,
        "by_status": by_status,
        "auto_reply_rate": round(auto / total, 4) if total else 0.0,
    }


def _reason_code(reason: str) -> str:
    """Shorten a guard reason to a stable label for counting.

    Example: "low retrieval similarity (0.21)" -> "low retrieval similarity".
    """
    code = reason.split(":", 1)[0] if reason.startswith("LLM unavailable") else reason
    return re.sub(r"\s*\(.*\)$", "", code).strip()


def analytics() -> dict:
    """Dashboard analytics: counts by status, category, priority, reason, and day."""
    with SessionLocal() as session:
        rows = session.execute(
            select(
                Ticket.category,
                Ticket.priority,
                Ticket.status,
                Ticket.escalation_reasons,
                Ticket.created_at,
                Ticket.edited_reply,
                Ticket.predicted_category,
                Ticket.predicted_priority,
                Ticket.corrected_category,
                Ticket.corrected_priority,
                Ticket.escalated_to_admin,
            )
        ).all()

    total = len(rows)
    by_status = Counter(row.status for row in rows)
    by_category = Counter(row.category or "unknown" for row in rows)
    by_priority = Counter(row.priority or "unknown" for row in rows)

    reasons: Counter = Counter()
    for row in rows:
        if row.escalation_reasons:
            for reason in json.loads(row.escalation_reasons):
                reasons[_reason_code(reason)] += 1

    today = datetime.now(timezone.utc).date()
    per_day = {(today - timedelta(days=i)).isoformat(): 0 for i in range(6, -1, -1)}
    for row in rows:
        try:
            day = datetime.fromisoformat(row.created_at).date().isoformat()
        except (TypeError, ValueError):
            continue
        if day in per_day:
            per_day[day] += 1

    approved_rows = [r for r in rows if r.status == "approved"]
    edited = sum(1 for r in approved_rows if r.edited_reply)
    edit_rate = round(edited / len(approved_rows), 4) if approved_rows else 0.0

    cat_rows = [r for r in rows if r.corrected_category]
    pri_rows = [r for r in rows if r.corrected_priority]
    corrections = {
        "corrected_category": len(cat_rows),
        "corrected_priority": len(pri_rows),
        "category_accuracy": (
            round(sum(1 for r in cat_rows if r.predicted_category == r.corrected_category) / len(cat_rows), 4)
            if cat_rows else None
        ),
        "priority_accuracy": (
            round(sum(1 for r in pri_rows if r.predicted_priority == r.corrected_priority) / len(pri_rows), 4)
            if pri_rows else None
        ),
    }

    return {
        "total": total,
        "escalated_to_admin": sum(1 for r in rows if r.escalated_to_admin),
        "by_status": dict(by_status),
        "by_category": dict(by_category),
        "by_priority": dict(by_priority),
        "escalation_reasons": dict(reasons.most_common()),
        "auto_reply_rate": round(by_status.get("auto_replied", 0) / total, 4) if total else 0.0,
        "approval_rate": round(by_status.get("approved", 0) / total, 4) if total else 0.0,
        "edit_rate": edit_rate,
        "corrections": corrections,
        "tickets_per_day": [{"date": day, "count": count} for day, count in per_day.items()],
    }


# ---------------------------------------------------------------------------
# Orders (used to verify customers and to give the reply real order facts)
# ---------------------------------------------------------------------------

_ORDER_FIELDS = (
    "order_id",
    "customer_email",
    "customer_name",
    "status",
    "items",
    "total",
    "placed_at",
    "shipped_at",
    "delivered_at",
)


def _clean_order_id(order_id: str) -> str:
    return order_id.strip().upper()


def _to_order_dict(order: Order) -> dict:
    return {
        "order_id": order.order_id,
        "customer_email": order.customer_email,
        "customer_name": order.customer_name,
        "status": order.status,
        "items": order.items,
        "total": order.total,
        "placed_at": order.placed_at,
        "shipped_at": order.shipped_at,
        "delivered_at": order.delivered_at,
    }


def upsert_order(data: dict) -> dict:
    """Add or replace one order record."""
    order_id = _clean_order_id(str(data.get("order_id", "")))
    email = str(data.get("customer_email", "")).strip().lower()
    if not order_id or not email:
        raise ValueError("An order needs an order_id and a customer_email.")
    total = data.get("total")
    try:
        total = float(total) if total not in (None, "") else None
    except (TypeError, ValueError):
        total = None
    with SessionLocal() as session:
        order = session.get(Order, order_id) or Order(order_id=order_id)
        order.customer_email = email
        order.customer_name = (data.get("customer_name") or "").strip() or None
        order.status = (data.get("status") or "").strip() or None
        order.items = (data.get("items") or "").strip() or None
        order.total = total
        order.placed_at = (data.get("placed_at") or "").strip() or None
        order.shipped_at = (data.get("shipped_at") or "").strip() or None
        order.delivered_at = (data.get("delivered_at") or "").strip() or None
        session.add(order)
        session.commit()
        session.refresh(order)
        return _to_order_dict(order)


def count_orders() -> int:
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(Order)) or 0


def list_orders() -> list[dict]:
    """All order records, sorted by order number (admin page)."""
    with SessionLocal() as session:
        rows = session.scalars(select(Order).order_by(Order.order_id)).all()
        return [_to_order_dict(r) for r in rows]


def delete_order(order_id: str) -> bool:
    """Delete one order record. Return True when it existed."""
    cleaned = _clean_order_id(order_id)
    with SessionLocal() as session:
        order = session.get(Order, cleaned)
        if not order:
            return False
        session.delete(order)
        session.commit()
        return True


def import_orders(rows: list[dict], replace: bool = True) -> int:
    """Add order rows. replace=True swaps the full list; replace=False adds and updates."""
    records: dict[str, Order] = {}
    for data in rows:
        order_id = _clean_order_id(str(data.get("order_id", "")))
        email = str(data.get("customer_email", "")).strip().lower()
        if not order_id or not email:
            continue
        total = data.get("total")
        try:
            total = float(total) if total not in (None, "") else None
        except (TypeError, ValueError):
            total = None
        # A later row with the same order number replaces the earlier row.
        records[order_id] = Order(
            order_id=order_id,
            customer_email=email,
            customer_name=(data.get("customer_name") or "").strip() or None,
            status=(data.get("status") or "").strip() or None,
            items=(data.get("items") or "").strip() or None,
            total=total,
            placed_at=(data.get("placed_at") or "").strip() or None,
            shipped_at=(data.get("shipped_at") or "").strip() or None,
            delivered_at=(data.get("delivered_at") or "").strip() or None,
        )
    fields = (
        "customer_email",
        "customer_name",
        "status",
        "items",
        "total",
        "placed_at",
        "shipped_at",
        "delivered_at",
    )
    with SessionLocal() as session:
        if replace:
            session.execute(delete(Order))
        for order_id, new_order in records.items():
            existing = None if replace else session.get(Order, order_id)
            if existing is None:
                session.add(new_order)
            else:
                for field in fields:
                    setattr(existing, field, getattr(new_order, field))
        session.commit()
    return len(records)


def load_orders_csv(path=None) -> int:
    """Import orders from a CSV file (order_id, customer_email, ...). Return the row count."""
    from src.config import ORDERS_CSV

    csv_path = Path(path) if path else ORDERS_CSV
    if not csv_path.is_file():
        return 0
    count = 0
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if not (row.get("order_id") or "").strip():
                continue
            upsert_order(row)
            count += 1
    return count


def order_facts(order: dict) -> dict:
    """Order fields safe to show to the customer and to give the reply draft."""
    return {key: order.get(key) for key in _ORDER_FIELDS if key != "customer_email" and order.get(key) is not None}


def check_order(order_id: str | None, email: str | None) -> dict:
    """Verify a customer by order number plus email. Never return facts on a mismatch."""
    cleaned_id = _clean_order_id(order_id or "")
    cleaned_email = (email or "").strip().lower()
    if not cleaned_id:
        return {"order_id": None, "verified": False, "reason": "no_order_id", "order": None}
    with SessionLocal() as session:
        order = session.get(Order, cleaned_id)
        if not order:
            return {"order_id": cleaned_id, "verified": False, "reason": "order_not_found", "order": None}
        data = _to_order_dict(order)
    if not cleaned_email or data["customer_email"].strip().lower() != cleaned_email:
        return {"order_id": cleaned_id, "verified": False, "reason": "email_mismatch", "order": None}
    return {"order_id": cleaned_id, "verified": True, "reason": None, "order": order_facts(data)}


# ---------------------------------------------------------------------------
# Users (agents and admins)
# ---------------------------------------------------------------------------

def _to_user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "is_active": bool(user.is_active),
        "created_at": user.created_at,
    }


def count_users() -> int:
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(User)) or 0


def create_user(email: str, name: str, password_hash: str, role: str = "agent") -> dict:
    user = User(
        email=email.strip().lower(),
        name=name.strip(),
        password_hash=password_hash,
        role=role,
        is_active=True,
        created_at=_now(),
    )
    with SessionLocal() as session:
        session.add(user)
        session.commit()
        session.refresh(user)
        return _to_user_dict(user)


def get_user(user_id: int) -> dict | None:
    with SessionLocal() as session:
        user = session.get(User, user_id)
        return _to_user_dict(user) if user else None


def get_user_with_hash(email: str) -> dict | None:
    """Return the user row including password_hash (for login only)."""
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == email.strip().lower()))
        if not user:
            return None
        data = _to_user_dict(user)
        data["password_hash"] = user.password_hash
        return data


def list_users() -> list[dict]:
    with SessionLocal() as session:
        users = session.scalars(select(User).order_by(User.id)).all()
        return [_to_user_dict(u) for u in users]


def update_user(user_id: int, **fields) -> dict | None:
    unknown = set(fields) - _USER_UPDATABLE_FIELDS
    if unknown:
        raise ValueError(f"Unknown user fields: {sorted(unknown)}")
    if "role" in fields and fields["role"] not in ("admin", "agent"):
        raise ValueError("Role must be 'admin' or 'agent'")
    with SessionLocal() as session:
        user = session.get(User, user_id)
        if not user:
            return None
        for key, value in fields.items():
            setattr(user, key, value)
        session.commit()
        session.refresh(user)
        return _to_user_dict(user)


def random_password(length: int = 16) -> str:
    alphabet = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))


# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------

def _to_audit_dict(entry: AuditLog) -> dict:
    return {
        "id": entry.id,
        "user_email": entry.user_email,
        "action": entry.action,
        "ticket_id": entry.ticket_id,
        "detail": entry.detail,
        "created_at": entry.created_at,
    }


def add_audit(user_email: str, action: str, ticket_id: int | None = None, detail: str = "") -> dict:
    entry = AuditLog(
        user_email=user_email,
        action=action,
        ticket_id=ticket_id,
        detail=detail or None,
        created_at=_now(),
    )
    with SessionLocal() as session:
        session.add(entry)
        session.commit()
        session.refresh(entry)
        return _to_audit_dict(entry)


def list_audit(limit: int = 50, ticket_id: int | None = None) -> list[dict]:
    stmt = select(AuditLog).order_by(AuditLog.id.desc()).limit(max(1, min(limit, 200)))
    if ticket_id is not None:
        stmt = stmt.where(AuditLog.ticket_id == ticket_id)
    with SessionLocal() as session:
        rows = session.scalars(stmt).all()
        return [_to_audit_dict(r) for r in rows]
