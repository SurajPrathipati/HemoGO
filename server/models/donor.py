from sqlalchemy import BigInteger, Boolean, Date, DateTime, Enum, Integer, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


BLOOD_GROUPS = (
    "A_POSITIVE",
    "A_NEGATIVE",
    "B_POSITIVE",
    "B_NEGATIVE",
    "AB_POSITIVE",
    "AB_NEGATIVE",
    "O_POSITIVE",
    "O_NEGATIVE",
)

GENDERS = (
    "MALE",
    "FEMALE",
    "OTHER",
    "PREFER_NOT_TO_SAY",
)


class DonorProfile(Base):
    __tablename__ = "donor_profiles"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        unique=True,
        nullable=False,
    )

    blood_group: Mapped[str] = mapped_column(
        Enum(*BLOOD_GROUPS, name="donor_blood_group"),
        nullable=False,
    )

    date_of_birth: Mapped[object] = mapped_column(
        Date,
        nullable=False,
    )

    gender: Mapped[str] = mapped_column(
        Enum(*GENDERS, name="donor_gender"),
        nullable=False,
    )

    preliminary_eligible: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )

    medically_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )

    donor_status: Mapped[str] = mapped_column(
        Enum("ACTIVE", "INACTIVE", name="donor_status"),
        default="INACTIVE",
        nullable=False,
    )

    dnd_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )

    last_donation_at: Mapped[object | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    next_eligible_at: Mapped[object | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    successful_donations: Mapped[int] = mapped_column(
        Integer,
        default=0,
    )

    total_accepted_requests: Mapped[int] = mapped_column(
        Integer,
        default=0,
    )

    total_completed_requests: Mapped[int] = mapped_column(
        Integer,
        default=0,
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


class DonorLocation(Base):
    __tablename__ = "donor_locations"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    donor_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    latitude: Mapped[float] = mapped_column(
        nullable=False,
    )

    longitude: Mapped[float] = mapped_column(
        nullable=False,
    )

    accuracy_meters: Mapped[float | None] = mapped_column(
        nullable=True,
    )

    recorded_at: Mapped[object] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )

    is_current: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )