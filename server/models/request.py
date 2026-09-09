from sqlalchemy import BigInteger, DateTime, Enum, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class BloodRequest(Base):
    __tablename__ = "blood_requests"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    request_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    recipient_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    hospital_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    blood_group: Mapped[str] = mapped_column(
        Enum(
            "A_POSITIVE",
            "A_NEGATIVE",
            "B_POSITIVE",
            "B_NEGATIVE",
            "AB_POSITIVE",
            "AB_NEGATIVE",
            "O_POSITIVE",
            "O_NEGATIVE",
            name="blood_group",
        ),
        nullable=False,
    )

    component_type: Mapped[str] = mapped_column(
        Enum(
            "WHOLE_BLOOD",
            "PRBC",
            "PLASMA",
            "PLATELETS",
            "CRYOPRECIPITATE",
            name="component_type",
        ),
        nullable=False,
        default="WHOLE_BLOOD",
    )

    units_required: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    urgency: Mapped[str] = mapped_column(
        Enum(
            "GENERAL",
            "CRITICAL",
            "EMERGENCY",
            name="urgency",
        ),
        nullable=False,
    )

    medical_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    patient_latitude: Mapped[float] = mapped_column(
        nullable=False,
    )

    patient_longitude: Mapped[float] = mapped_column(
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        Enum(
            "PENDING_ADMIN",
            "APPROVED",
            "REJECTED",
            "MATCHING",
            "DONOR_ASSIGNED",
            "IN_PROGRESS",
            "COMPLETED",
            "CANCELLED",
            "EXPIRED",
            name="blood_request_status",
        ),
        nullable=False,
        default="PENDING_ADMIN",
    )

    admin_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    approved_at: Mapped[object | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    completed_at: Mapped[object | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    created_at: Mapped[object] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )

    updated_at: Mapped[object] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )


class RequestApproval(Base):
    __tablename__ = "request_approvals"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    request_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    admin_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    decision: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    remarks: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    decided_at: Mapped[object] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )