from sqlalchemy import BigInteger, Date, Enum, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class RecipientProfile(Base):
    __tablename__ = "recipient_profiles"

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

    blood_group: Mapped[str | None] = mapped_column(
        Enum(
            "A_POSITIVE",
            "A_NEGATIVE",
            "B_POSITIVE",
            "B_NEGATIVE",
            "AB_POSITIVE",
            "AB_NEGATIVE",
            "O_POSITIVE",
            "O_NEGATIVE",
            name="recipient_blood_group",
        ),
        nullable=True,
    )

    date_of_birth: Mapped[object | None] = mapped_column(
        Date,
        nullable=True,
    )

    gender: Mapped[str | None] = mapped_column(
        Enum(
            "MALE",
            "FEMALE",
            "OTHER",
            "PREFER_NOT_TO_SAY",
            name="recipient_gender",
        ),
        nullable=True,
    )

    emergency_contact_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    emergency_contact_phone: Mapped[str | None] = mapped_column(
        String(20),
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