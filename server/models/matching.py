from sqlalchemy import BigInteger, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class DonorMatch(Base):
    __tablename__ = "donor_matches"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    request_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    donor_id: Mapped[int] = mapped_column(BigInteger, nullable=False)

    priority_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    match_score: Mapped[float] = mapped_column(Float, nullable=False)

    distance_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    estimated_travel_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    donation_gap_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    success_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    route_hospital_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    status: Mapped[str] = mapped_column(String(50), nullable=False, default="QUEUED")

    notification_sent_at: Mapped[object | None] = mapped_column(DateTime, nullable=True)
    response_at: Mapped[object | None] = mapped_column(DateTime, nullable=True)
    assigned_at: Mapped[object | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[object | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[object] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )


class DonorResponse(Base):
    __tablename__ = "donor_responses"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    match_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    donor_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    response: Mapped[str] = mapped_column(String(30), nullable=False)
    responded_at: Mapped[object] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)