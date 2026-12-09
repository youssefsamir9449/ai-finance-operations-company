"""Support tickets (TIS-001 Part 8.4 item 6)."""
from __future__ import annotations

import uuid

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDPrimaryKeyMixin

STATUSES = ("open", "in_progress", "resolved", "closed")


class SupportRequest(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "support_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'in_progress', 'resolved', 'closed')",
            name="ck_support_request_status",
        ),
        {"schema": "core"},
    )

    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    opened_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    opened_by_client_user: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    client_note: Mapped[str | None] = mapped_column(Text)
    # Never returned to a portal caller: TIS-001 Part 8.4 keeps internal
    # discussion out of the client's view.
    internal_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[object] = mapped_column(DateTime(timezone=True))
