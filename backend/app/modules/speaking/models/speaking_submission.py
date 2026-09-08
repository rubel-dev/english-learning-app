from datetime import datetime
import uuid

from sqlalchemy import DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SpeakingSubmission(Base):
    __tablename__ = "speaking_submissions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    speaking_challenge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "speaking_challenges.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    youtube_url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    is_global_published: Mapped[bool] = mapped_column(
        
        default=False,
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "speaking_challenge_id",
            name="uq_user_speaking_challenge_submission",
        ),
    )